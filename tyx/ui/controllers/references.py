"""Coordinate project indexing, navigation and reference updates."""
from __future__ import annotations
from typing import Callable, TYPE_CHECKING
from concurrent.futures import Future, ThreadPoolExecutor
from copy import copy
from pathlib import Path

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
from tyx.core.project import ProjectIndex, includes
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
		self.pending_navigation: Callable[[], None] | None = None
		self.index_pool: ThreadPoolExecutor | None=None
		self.index_future: Future[ProjectIndex] | None=None
		self.index_timer: str | None=None
		self.pending_document: Document | None=None
		self.index_generation=0

	def close(self) -> None:
		"""Close the reference controller and release its resources."""
		self.token += 1
		self.pending_navigation = None
		self.cancel_deferred_index()
		if self.index_pool is not None:self.index_pool.shutdown(wait=False,cancel_futures=True)
		for timer in self.timers: self.app.after_cancel(timer)
		self.timers.clear()

	def references_available(self) -> bool:
		"""Return the references available for the reference controller.

		Returns
		-------
		bool
			The references available for the reference controller.
		"""
		return not self.index_pending and self.app.references_ready and not self.app.loading_document and all(session.editor.projection_ready for session in self.app.sessions())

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
		ready=ready and not self.index_pending
		self.app.references_ready = ready
		state = ["!disabled"] if ready else ["disabled"]
		panels=self.app.navigation_panels()
		outline=self.app.dock_host.panels['outline']
		toolbar_reference=self.app.toolbar_buttons['Reference']
		for widget in [toolbar_reference]+[widget for panel in panels for widget in (panel.tree,panel.goto_button,panel.label_button) if widget is not None]:
			insert_control=widget is toolbar_reference or any(widget is panel.label_button for panel in panels)
			enabled=ready and (self.app.active_view.supports_references or not insert_control)
			if outline.bookmark_navigation is not None and widget in (outline.tree,outline.goto_button):enabled=True
			if getattr(widget,'_reference_enabled',None) != enabled:
				widget.state(['!disabled'] if enabled else ['disabled']); widget._reference_enabled = enabled
		for session in self.app.sessions():
			button = getattr(session, "toolbar_buttons", {}).get("Reference")
			if button is not None and getattr(button,'_reference_enabled',None) != ready:
				button.state(state); button._reference_enabled = ready
		if ready and self.pending_navigation is not None and self.references_available():
			jump=self.pending_navigation;self.pending_navigation=None
			self.schedule_navigation(jump)

	def begin_reference_loading(self) -> None:
		"""Begin the reference loading."""
		if self.app.reference_ready_timer is not None:
			self.app.after_cancel(self.app.reference_ready_timer)
			self.app.reference_ready_timer = None
		self.app.loading_document = True
		self.app.set_reference_controls(False)

	def update_reference_access(self) -> None:
		"""Update the reference access."""
		if self.app.document.read_only or self.index_pending:self.app.set_reference_controls(False);return
		if not self.app.loading_document:
			self.app.set_reference_controls(all(session.editor.projection_ready for session in self.app.sessions()))
		else:self.layout_changed()

	def layout_changed(self) -> None:
		"""Coalesce projection, preview and geometry completions into one check.

		The idle callback never retries itself. Each outstanding layout operation
		or render completion requests another check when its work finishes.
		"""
		if getattr(self.app,'_closing',False) or not hasattr(self.app,'active_view'):return
		if self.app.loading_document and self.app.reference_ready_timer is None:
			self.app.reference_ready_timer=self.app.after_idle(self.app.finish_reference_loading)

	def finish_reference_loading(self) -> None:
		"""Finish the reference loading."""
		self.app.reference_ready_timer = None
		if self.index_pending or not self.app.loading_document or self.app.document.read_only or not all(session.editor.projection_ready for session in self.app.sessions()):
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
		if pending:return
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

	@property
	def index_pending(self) -> bool:
		"""Report whether startup project navigation is awaiting current results."""
		return self.pending_document is not None

	def cancel_deferred_index(self) -> None:
		"""Invalidate pending results and cancel an unstarted request."""
		self.index_generation+=1
		self.pending_document=None
		if self.index_timer is not None:self.app.after_cancel(self.index_timer);self.index_timer=None

	@staticmethod
	def collect_project(project: ProjectIndex, document: Document, entry_path: Path | None, open_documents: dict[Path, Document], commands: tuple[str,...], archive_root: Path | None) -> ProjectIndex:
		"""Collect includes using only source models and filesystem inputs.

		Parameters
		----------
		project : ProjectIndex
			Index and cache owned by the current caller.
		document : Document
			Active document or isolated snapshot.
		entry_path : Path or None
			Project entry point, if different from the active document.
		open_documents : dict
			Live documents on Tk, or isolated snapshots on the worker.
		commands : tuple of str
			Configured inline commands.
		archive_root : Path or None
			Containment boundary for an archive project.

		Returns
		-------
		ProjectIndex
			Collected documents, diagnostics and watch paths.
		"""
		entry=document
		if entry_path and entry_path!=document.path:
			try:entry=project.read(entry_path,open_documents,commands)
			except (OSError,UnicodeError):pass
		project.collect(entry,open_documents,commands,root_directory=archive_root)
		return project

	def project_inputs(self) -> tuple[Document, Path | None, tuple[str,...], Path | None]:
		"""Capture the active project context on the Tk thread."""
		archive=self.app.active_tab.session.archive
		return (self.app.document,self.app.active_tab.project_entry,tuple(self.app.inline_commands),archive.root if archive is not None else None)

	def refresh_index(self) -> None:
		"""Refresh source navigation, deferring startup project discovery."""
		outline=self.app.dock_host.panels['outline']
		if self.app.active_view.populate_outline(outline):
			self.cancel_deferred_index()
			self.documents=[];self.issues=[]
			self.project.documents=[];self.project.watch_paths.clear()
			refs=self.app.dock_host.panels['references'];refs.populate([])
			self.app.rows=refs.targets;self.app.reference_rows={};self.app.reference_owners={};self.app.row_keys=refs.keys
			return
		document=self.app.document
		if (getattr(self.app,'_starting',False) and (document.path is not None or document.text)) or self.pending_document is document:
			# Do not populate obsolete projects when opening several startup files.
			if self.pending_document is not document:
				self.documents=[document];self.issues=[];self.project.watch_paths.clear()
				if not self.index_pending:
					for panel in self.app.navigation_panels():panel.populate([])
					self.app.set_reference_controls(False)
			self.pending_document=document
			self.index_generation+=1
			self.schedule_deferred_index()
			return
		self.cancel_deferred_index()
		self.refresh_index_now()

	def refresh_index_now(self) -> None:
		"""Collect navigation synchronously for ordinary context changes."""
		document,entry,commands,archive_root=self.project_inputs()
		open_documents={tab.document.path:tab.document for tab in self.app.tabs if tab.document.path}
		self.collect_project(self.project,document,entry,open_documents,commands,archive_root)
		self.display_index(self.project)

	def schedule_deferred_index(self) -> None:
		"""Coalesce startup opens and edits into a single idle request."""
		if self.index_pending and not getattr(self.app,'_starting',False) and self.index_timer is None and self.index_future is None:
			self.index_timer=self.app.after_idle(self.start_deferred_index)

	def start_deferred_index(self) -> None:
		"""Use a worker only when the project needs disk include discovery."""
		self.index_timer=None
		document,entry,commands,archive_root=self.project_inputs()
		if self.pending_document is not document:return
		if (not entry or entry==document.path) and not any(includes(document)):
			self.pending_document=None
			self.refresh_index_now()
			self.app.files.sync_watches()
			self.app.update_reference_access()
			return
		generation=self.index_generation
		# Isolate the worker from live text/undo mutations. The syntax index is
		# replaced (not mutated in place) by structural or incremental edits;
		# discovery only reads its include spans.
		originals=[tab.document for tab in self.app.tabs]
		if document not in originals:originals.append(document)
		copies={original:copy(original) for original in originals}
		live_by_copy={snapshot:original for original,snapshot in copies.items()}
		open_documents={snapshot.path:snapshot for snapshot in copies.values() if snapshot.path}
		context=(document,entry,commands,archive_root)
		project=ProjectIndex()
		project.cache.update((path,(stamp,copy(cached))) for path,(stamp,cached) in self.project.cache.items())
		if self.index_pool is None:self.index_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='project-index')
		self.index_future=self.index_pool.submit(self.collect_project,project,copies[document],entry,open_documents,commands,archive_root)
		def completed(future: Future[ProjectIndex]) -> None:
			if future is not self.index_future:return
			self.index_future=None
			if not self.index_pending:return
			current=generation==self.index_generation and context==self.project_inputs()
			current=current and all(original.text is snapshot.text and original.path==snapshot.path and original.original_bytes is snapshot.original_bytes for original,snapshot in copies.items())
			if not current:
				# Disk cache records are validated on the next read; reuse useful
				# work from a superseded startup request without publishing it.
				if not future.cancelled() and future.exception() is None:
					for path,record in future.result().cache.items():self.project.cache.setdefault(path,record)
					while len(self.project.cache)>256:self.project.cache.popitem(last=False)
				self.schedule_deferred_index()
				return
			self.pending_document=None
			try:
				result=future.result()
				result.documents=[live_by_copy.get(item,item) for item in result.documents]
				for item in result.documents:item.inline_commands=commands
				self.project=result
			except Exception as error:
				self.project.documents=[document]
				self.project.diagnostics=[f'Cannot index project: {error}']
				self.project.watch_paths=set()
			self.display_index(self.project)
			self.app.files.sync_watches()
			self.app.update_reference_access()
		from tyx.ui.completion_dispatch import watch_completion
		watch_completion(self.app,self.index_future,completed)

	def display_index(self, project: ProjectIndex) -> None:
		"""Install the collected navigation rows only on the Tk thread."""
		self.documents=project.documents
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
		self.pending_navigation=None
		token, tab = self.token,self.app.active_tab
		def jump() -> None:
			"""Move the active editor to the resolved navigation location."""
			if token!=self.token or tab is not self.app.active_tab: return
			if not self.app.references_available():
				self.pending_navigation=jump
				return
			if location.span is not None:
				if not self.app.finish_draft(): return
				self.app.navigate_source(location.span.start,location.span.end)
			else: tab.editor.focus_set()
		if self.app.references_available(): jump()
		else:self.pending_navigation=jump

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
