"""Coordinate project indexing, navigation and reference updates."""
from __future__ import annotations
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	from tyx.core.source_types import Target
	import tyx.ui.components.body_preview
	import tyx.ui.panels.docking
	import tyx.ui.controllers.external_files
	import tyx.ui.components.folded
	import tyx.ui.dialogs.help
	import tyx.ui.menus
	import tyx.ui.dialogs.preferences
	import tyx.core.project
	import tyx.services.rendering
	import tyx.application.startup
	import tyx.core.syntax


import tkinter as tk
from bisect import bisect_right
import re
from tkinter import ttk
from tyx.ui.dialogs.prompts import messagebox, simpledialog
from tyx.ui.icons import IconButton


from tyx.core.document import Document
from tyx.core.lexing import valid_label_name
from tyx.core.syntax import duplicate_names
from tyx.ui.panels.navigation import NavigationPanel
from tyx.core.project import ProjectIndex
from tyx.core.navigation import reference_targets


if TYPE_CHECKING:
	from tyx.ui.app import Application

class ReferenceController:
	"""Coordinate project indexes, navigation trees and reference actions."""

	def __init__(self, app: Application) -> None:
		"""Initialize the reference controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app = app
		self.project = ProjectIndex()
		self.documents: list[Document] = []
		self.issues: list[str] = []
		self.token = 0
		self.timers: set[str] = set()

	def close(self) -> None:
		"""Close the reference controller and release its resources."""
		self.token += 1
		for timer in self.timers: self.app.after_cancel(timer)
		self.timers.clear()

	def references_available(self) -> bool:
		"""Return the references available for the reference controller.

		Returns
		-------
		bool
			The references available for the reference controller.
		"""
		return self.app.references_ready and not self.app.loading_document and all(session.editor.projection_ready for session in self.app.sessions())

	def guard_reference_event(self, event: tk.Event | None=None) -> str | None:
		"""Return the guard reference event for the reference controller.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The guard reference event for the reference controller.
		"""
		if not self.app.references_available():
			self.app.status.set("Document is still loading; references will be available when the editor is ready.")
			return "break"
		return None

	def set_reference_controls(self, ready: bool) -> None:
		"""Set the reference controls.

		Parameters
		----------
		ready : bool
			Whether to enable ready for this operation.
		"""
		self.app.references_ready = ready
		state = ["!disabled"] if ready else ["disabled"]
		for widget in [self.app.toolbar_buttons["Reference"]]+[widget for panel in self.app.navigation_panels() for widget in (panel.tree,panel.goto_button,panel.label_button) if widget is not None]:
			insert_control=widget is self.app.toolbar_buttons['Reference'] or any(widget is panel.label_button for panel in self.app.navigation_panels())
			enabled=ready and (self.app.active_view.supports_references or not insert_control)
			outline=self.app.dock_host.panels['outline']
			if outline.bookmark_navigation is not None and widget in (outline.tree,outline.goto_button):enabled=True
			if getattr(widget,'_reference_enabled',None) != enabled:
				widget.state(['!disabled'] if enabled else ['disabled']); widget._reference_enabled = enabled
		for session in self.app.sessions():
			button = getattr(session, "toolbar_buttons", {}).get("Reference")
			if button is not None and getattr(button,'_reference_enabled',None) != ready:
				button.state(state); button._reference_enabled = ready

	def begin_reference_loading(self) -> None:
		"""Begin the reference loading."""
		if self.app.reference_ready_timer is not None:
			self.app.after_cancel(self.app.reference_ready_timer)
			self.app.reference_ready_timer = None
		self.app.loading_document = True
		self.app.set_reference_controls(False)

	def update_reference_access(self) -> None:
		"""Update the reference access."""
		if self.app.document.read_only:self.app.set_reference_controls(False);return
		if not self.app.loading_document:
			self.app.set_reference_controls(self.app.editor.projection_ready)
		elif self.app.reference_ready_timer is None and self.app.editor.projection_ready:
			if all(card.populated for session in self.app.active_view.render_sessions() for card in session.preview_bindings):
				self.app.reference_ready_timer = self.app.after_idle(self.app.finish_reference_loading)

	def finish_reference_loading(self) -> None:
		"""Finish the reference loading."""
		self.app.reference_ready_timer = None
		if not self.app.loading_document or not self.app.editor.projection_ready:
			return
		if not all(card.populated for session in self.app.active_view.render_sessions() for card in session.preview_bindings):
			return
		# Let geometry callbacks triggered by new images finish before a jump
		# can unfold components and set the selection in a newly created field.
		pending = False
		for session in self.app.active_view.render_sessions():
			pending |= session.layout_pending()
			pending |= getattr(session, "timer", None) is not None
			pending |= getattr(session, "resize_pending", None) is not None
			for view in getattr(session.editor, "_views", {}).values():
				pending |= getattr(view.widget, "resize_pending", None) is not None
				pending |= getattr(view.widget, "layout_timer", None) is not None
		if pending:
			self.app.reference_ready_timer = self.app.after(16,self.app.finish_reference_loading)
			return
		self.app.loading_document = False
		self.app.set_reference_controls(True)

	def shift_navigation(self, document: Document) -> None:
		"""Update locations after prose edits without disk reads or tree rebuilding.

			Parameters
			----------
			document : Document
				Document supplying canonical source and its syntax index.
			"""
		from dataclasses import replace
		from tyx.core.project import Location
		before, after, edits = document.last_edit
		a, b, value = edits[0]
		delta = len(value)-(b-a)
		def shift(span: Span) -> Span | None:
			"""Return the shift for the shift navigation.

			Parameters
			----------
			span : Span
				Half-open source range identifying the affected construct.

			Returns
			-------
			Span | None
				The shift for the shift navigation.
			"""
			return replace(span, start=span.start+delta, end=span.end+delta) if span is not None and span.start >= b else span
		line_start = after.rfind('\n', 0, a)+1
		line_end = after.find('\n', a+len(value))
		line_end = len(after) if line_end < 0 else line_end
		line_change=value.count('\n')-before[a:b].count('\n')
		starts: list[int] = []
		for panel in self.app.navigation_panels():
			for row, location in list(panel.locations.items()):
				if location.document is not document: continue
				span = shift(location.span)
				panel.locations[row] = Location(document, span)
				if row in panel.targets:
					target = panel.targets[row]
					panel.targets[row] = replace(target, span=shift(target.span), label=shift(target.label))
				if '/ref' in row and span is not None and (line_start <= span.start <= line_end or line_change and span.start>=a):
					if line_change and not starts:starts=[0]+[match.end() for match in re.finditer('\n',after)]
					line=bisect_right(starts,span.start) if starts else after.count('\n',0,span.start)+1
					first=starts[line-1] if starts else line_start
					last=(starts[line]-1 if line<len(starts) else len(after)) if starts else line_end
					preview = after[first:last].strip()[:90]
					panel.tree.item(row, text=f'{document.path.name if document.path else "Untitled"}:{line}: {preview}')
		refs = self.app.dock_host.panels['references']
		self.app.reference_rows = {row:location.span for row,location in refs.locations.items() if '/ref' in row}

	def refresh_index(self) -> None:
		"""Refresh the index."""
		outline=self.app.dock_host.panels['outline']
		if self.app.active_view.populate_outline(outline):
			self.documents=[];self.issues=[]
			refs=self.app.dock_host.panels['references'];refs.populate([])
			self.app.rows=refs.targets;self.app.reference_rows={};self.app.reference_owners={};self.app.row_keys=refs.keys
			return
		open_documents = {tab.document.path:tab.document for tab in self.app.tabs if tab.document.path}
		entry = self.app.document
		if self.app.active_tab.project_entry and self.app.active_tab.project_entry != self.app.document.path:
			try: entry = self.project.read(self.app.active_tab.project_entry,open_documents,self.app.inline_commands)
			except (OSError,UnicodeError): pass
		archive=self.app.active_tab.session.archive
		self.documents = self.project.collect(entry,open_documents,self.app.inline_commands,root_directory=archive.root) if archive is not None else self.project.collect(entry,open_documents,self.app.inline_commands)
		# A removed include is still navigable while its tab is active.
		if self.app.document not in self.documents: self.documents.append(self.app.document)
		for panel in self.app.navigation_panels(): panel.populate(self.documents)
		refs = self.app.dock_host.panels['references']
		self.app.rows = refs.targets
		self.app.reference_rows = {row:location.span for row,location in refs.locations.items() if '/ref' in row}
		self.app.reference_owners = {row:refs.tree.parent(row) for row in self.app.reference_rows}
		self.app.row_keys = refs.keys
		labels = [label.name for doc in self.documents for label in doc.index.labels]
		missing = sorted({ref.name for doc in self.documents for ref in doc.index.references}-set(labels))
		issues = list(self.project.diagnostics)
		duplicates = duplicate_names(labels)
		if duplicates: issues.append('Duplicate labels: '+', '.join(duplicates))
		if missing: issues.append('Unresolved references: '+', '.join(missing))
		self.issues = issues
		refs.diagnostics.configure(text="\n".join(issues[:4])+(f"\n…and {len(issues)-4} more issues" if len(issues)>4 else ""))
		if issues: refs.diagnostics.pack(fill="x",pady=(3,0))
		else: refs.diagnostics.pack_forget()

	def navigate_location(self,location: tyx.core.project.Location) -> None:
		"""Navigate the location.

		Parameters
		----------
		location : tyx.core.project.Location
			Location used by this operation.
		"""
		entry = self.app.active_tab.project_entry or self.app.document.path
		if location.document is not self.app.document:
			if not location.document.path: return
			tab = self.app.open_path(location.document.path,project_entry=entry,document=location.document)
			if tab is None: return
		self.token += 1
		token, tab = self.token,self.app.active_tab
		def jump() -> None:
			"""Move the active editor to the resolved navigation location."""
			if token!=self.token or tab is not self.app.active_tab: return
			if not self.app.references_available():
				self.app.schedule_navigation(jump,40)
				return
			if location.span is not None:
				if not self.app.finish_draft(): return
				self.app.navigate_source(location.span.start,location.span.end)
			else: tab.editor.focus_set()
		if self.app.references_available(): jump()
		else: self.app.schedule_navigation(jump)

	def schedule_navigation(self,callback: Callable[[], None],delay: int=0) -> None:
		"""Schedule the navigation.

		Parameters
		----------
		callback : Callable[[], None]
			Callable invoked when the operation produces its result.
		delay : int, optional
			Delay before the deferred operation is attempted.
		"""
		def run() -> None:
			"""Run the schedule navigation."""
			self.timers.discard(timer)
			callback()
		timer = self.app.after(delay,run)
		self.timers.add(timer)

	def goto_selected(self,event: tk.Event | None=None) -> str:
		"""Return the goto selected for the reference controller.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The goto selected for the reference controller.
		"""
		return self.app.dock_host.panels['references'].go(event)

	def ensure_label(self, target: Target) -> str | None:
		"""Ensure the label.

		Parameters
		----------
		target : Target
			Destination or indexed target for the operation.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		if target.label:
			return target.label.name
		name = simpledialog.askstring("Label target", "New Typst label (without angle brackets):", initialvalue=target.kind + "-", parent=self.app)
		if not name:
			return None
		if not valid_label_name(name) or any(s.name == name for s in self.app.document.index.labels):
			messagebox.showerror("Invalid label", "Choose a unique label using letters, numbers, underscores, hyphens, dots, or colons. Start with a letter, number, or underscore.", parent=self.app)
			return None
		span = target.span
		text = self.app.document.text[span.start:span.end]
		if target.kind == "table" and text.startswith("#table"):
			value = "#figure(" + text[1:] + f") <{name}>"
			self.app.document.replace(span.start, span.end, value, span.start)
		else:
			self.app.document.replace(span.end, span.end, f" <{name}>", span.start)
		self.app.changed(span.start)
		return name

	def label_selected(self,panel: NavigationPanel | None=None) -> None:
		"""Navigate to the selected label or reference in its document.

		Parameters
		----------
		panel : NavigationPanel | None, optional
			Dockable panel to update or inspect.
		"""
		if self.app.guard_reference_event()=='break': return
		panel = panel or self.app.dock_host.panels['references']
		selection = panel.tree.selection()
		if not selection: return
		row = selection[0]
		if row not in panel.targets: row = panel.tree.parent(row)
		target = panel.targets.get(row)
		if target is None: return
		old = target.label.name
		name = simpledialog.askstring('Rename label','New label; references in all included files will be updated:',initialvalue=old,parent=self.app)
		if not name or name==old: return
		if sum(label.name==old for doc in self.documents for label in doc.index.labels)!=1:
			messagebox.showerror('Cannot rename label','Resolve duplicate definitions of this label first.',parent=self.app); return
		if not valid_label_name(name) or any(label.name==name for doc in self.documents for label in doc.index.labels):
			messagebox.showerror('Invalid label','Choose a valid, unique label.',parent=self.app); return
		original,entry = self.app.active_tab,self.app.active_tab.project_entry or self.app.document.path
		changes = []
		for doc in list(self.documents):
			edits = [(label.start,label.end,'<'+name+'>') for label in doc.index.labels if label.name==old]
			edits += [(ref.start,ref.end,('<'+name+'>' if ref.kind=='label_reference' else '@'+name)) for ref in doc.index.references if ref.name==old]
			if edits:
				tab = next((tab for tab in self.app.tabs if tab.document is doc),None)
				if tab is None: tab = self.app.open_path(doc.path,project_entry=entry,document=doc)
				if tab is None or not tab.finish_draft(): return
				changes.append((tab,edits))
		for tab,edits in changes:
			tab.document.replace_many(edits,tab.editor.source_offset('insert'))
			self.app.document_changed(tab,tab.editor.source_offset('insert'))
		self.app.activate_tab(original)
		self.app.status.set(f'Renamed {old} to {name} in {len(changes)} file(s). Save all to write changes; each file has its own undo history.')

	def pick_reference(self) -> str:
		"""Return the pick reference for the reference controller.

		Returns
		-------
		str
			The pick reference for the reference controller.
		"""
		if self.app.guard_reference_event() == "break":
			return "break"
		session = self.app.active_session()
		if not session.finish_draft():
			return "break"
		cursor = session.editor.source_offset("insert")
		targets = [target for doc in self.documents for target in reference_targets(doc.index)]
		if session is not self.app.active_view:
			targets += reference_targets(session.document.index)
		if not targets:
			messagebox.showinfo("References", "There are no labeled equations, figures, or headings to reference.", parent=self.app)
			return "break"
		dialog = tk.Toplevel(self.app)
		from tyx.ui.themes.surfaces import register_surface
		register_surface(dialog)
		dialog.title("Insert reference")
		dialog.transient(self.app)
		dialog.geometry("650x360")
		tree = ttk.Treeview(dialog, columns=("kind", "description"), show="headings", selectmode="browse")
		for column, title, width in (("kind", "Kind", 90), ("description", "Label / source preview", 500)):
			tree.heading(column, text=title)
			tree.column(column, width=width)
		for i, target in enumerate(targets):
			tree.insert("", "end", iid=str(i), values=(target.kind, (target.label.name + " — " if target.label else "") + target.description))
		bar = ttk.Scrollbar(dialog, command=tree.yview)
		tree.configure(yscrollcommand=bar.set)
		bar.pack(side="right", fill="y")
		tree.pack(fill="both", expand=True, padx=8, pady=8)
		def choose(event: tk.Event | None=None) -> str | None:
			"""Choose the pick reference.

			Parameters
			----------
			event : tk.Event | None, optional
				Event that triggered this handler; omitted for a direct call.

			Returns
			-------
			str | None
				Result of the operation, or None when no value is available.
			"""
			if self.app.guard_reference_event() == "break":
				return "break"
			selected = tree.selection()
			if not selected:
				return None
			target = targets[int(selected[0])]
			name = target.label.name
			position = cursor
			session.document.replace(position, position, "@" + name, position)
			session.changed(position + len(name) + 1)
			dialog.destroy()
			session.editor.focus_set()
			self.app.status.set("Reference inserted. Equation targets need Typst equation numbering enabled in the document.")
			return None
		IconButton(dialog, text="Insert reference", command=choose).pack(pady=(0, 8))
		tree.bind("<Double-1>", choose)
		dialog.shortcut_context = "reference"
		dialog.accept_reference = choose
		tree.bind("<Return>", choose)
		dialog.bind("<Escape>", lambda e: dialog.destroy())
		tree.selection_set("0")
		tree.focus("0")
		dialog.grab_set()
		tree.focus_set()
		return "break"

	def navigation_panels(self) -> list[NavigationPanel]:
		"""Return the navigation panels for the reference controller.

		Returns
		-------
		list[NavigationPanel]
			The navigation panels for the reference controller.
		"""
		return [panel for panel in self.app.dock_host.panels.values() if isinstance(panel,NavigationPanel)]
