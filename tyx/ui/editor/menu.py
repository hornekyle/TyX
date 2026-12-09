"""Provide themed editor actions that preserve source selections.

Selection-preserving editor context actions using the application's themed
menu.
"""
from __future__ import annotations
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText
	import _tkinter
	import types
	import tyx.ui.components.fragments
	import tyx.ui.editor.text
	import tyx.ui.components.folded
	import tyx.ui.workspace.view


import tkinter as tk
from tyx.ui.menus import Menu


class EditorMenu:
	def __init__(self, widget: tk.Text, session: tyx.ui.components.fragments.FragmentSession|tyx.ui.components.folded.ReadOnlyPreview|tyx.ui.workspace.view.DocumentTab) -> None:
		"""Initialize the editor menu.

		Parameters
		----------
		widget : tk.Text
			Widget to configure, inspect or associate with the operation.
		session : tyx.ui.components.fragments.FragmentSession | tyx.ui.components.folded.ReadOnlyPreview | tyx.ui.workspace.view.DocumentTab
			Shared document or editing session for this operation.
		"""
		self.widget, self.session = widget, session
		self.root = session.root_application
		self.menu = None
		self.closed = False
		widget.editor_menu = self
		widget.bind('<Button-3>', self.popup)
		self.root.shortcuts.install(widget)
		if widget.tk.call('tk', 'windowingsystem') == 'aqua':
			widget.bind('<Control-Button-1>', self.popup)
		widget.bind('<Destroy>', self.destroyed, add=True)
		widget.bind('<<ProjectionChanged>>', self.projection_changed, add=True)

	@property
	def projected(self) -> bool:
		"""Return the projected for the editor menu.

		Returns
		-------
		bool
			The projected for the editor menu.
		"""
		return hasattr(self.widget, 'source_offset')

	def run(self, command: Callable[[], object]) -> None:
		"""Run the editor menu.

		Parameters
		----------
		command : Callable[[], object]
			Command name, callback or source command to process.
		"""
		if self.closed or not self.widget.winfo_exists():return
		if self.menu is not None:self.menu.unpost()
		view = self.session.document_tab
		if self.root.active_view is not view:self.root.activate_tab(view.owner_doc, view=view)
		self.widget.focus_set()
		try:command()
		except tk.TclError as error:
			if not getattr(self.root, '_closing', False):self.root.status.set(str(error))

	def keyboard_popup(self, event: tk.Event | None=None) -> str:
		"""Return the keyboard popup for the editor menu.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The keyboard popup for the editor menu.
		"""
		box = self.widget.bbox('insert')
		x, y = (box[0], box[1]+box[3]) if box else (4, 4)
		from types import SimpleNamespace
		return self.popup(SimpleNamespace(x_root=self.widget.winfo_rootx()+x,
			y_root=self.widget.winfo_rooty()+y), index=self.widget.index('insert'))

	def popup(self, event: tk.Event|types.SimpleNamespace, spelling_item: tuple[int, int, str, list[str]] | None=None, *, index: _tkinter.Tcl_Obj|str|None=None) -> str:
		"""Popup the editor menu.

		Parameters
		----------
		event : tk.Event | types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		spelling_item : tuple[int, int, str, list[str]] | None, optional
			Spelling item used by this operation.
		index : _tkinter.Tcl_Obj | str | None, optional
			Index identifying the requested item or source position.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.closed:return 'break'
		widget, session, root = self.widget, self.session, self.root
		view = session.document_tab
		if root.active_view is not view:root.activate_tab(view.owner_doc, view=view)
		widget.focus_set()
		index = index or widget.index(f'@{event.x_root-widget.winfo_rootx()},{event.y_root-widget.winfo_rooty()}')
		ready = not self.projected or widget.projection_ready
		selected = bool(widget.tag_ranges('sel')) and ready
		readonly = str(widget.cget('state')) == 'disabled' or getattr(session, 'spell_readonly', False)
		editable = ready and not readonly and (not self.projected or session.draft is None and session.other_view_draft() is None)
		if ready and not selected:
			widget.mark_set('insert', index)
			if self.projected:widget.set_selection_anchor()
		if self.menu is not None:self.menu.destroy()
		menu = self.menu = Menu(widget, tearoff=False)
		def add(label: str, command: Callable, enabled: bool=True, shortcut: str | None=None) -> None:
			"""Add the popup.

			Parameters
			----------
			label : str
				Label identifying the item or reference target.
			command : Callable
				Command name, callback or source command to process.
			enabled : bool, optional
				Whether the associated feature is enabled.
			shortcut : str | None, optional
				Shortcut used by this operation.
			"""
			menu.add_command(label=label, command=lambda:self.run(command), state='normal' if enabled else 'disabled',
				accelerator=root.shortcuts.label(shortcut) if shortcut else '')

		overlay = getattr(widget, 'spelling', None)
		if overlay is not None:
			overlay.menu = menu  # Preserve the spelling menu's public inspection hook.
			if spelling_item is None and ready:spelling_item = overlay.item_at(index)
			if spelling_item is not None and editable:
				for suggestion in spelling_item[3][:5]:
					add(suggestion, lambda value=suggestion:overlay.correct(spelling_item, value))
				if not spelling_item[3]:add('No suggestions', lambda:None, False)
				menu.add_separator()
				add('Ignore word for this session', lambda:overlay.ignore(spelling_item[2]))
				add('Add to personal dictionary', lambda:overlay.add(spelling_item[2]))
				menu.add_separator()

		try:clipboard = bool(widget.clipboard_get())
		except tk.TclError:clipboard = False
		add('Cut', lambda:widget.event_generate('<<Cut>>'), editable and selected, 'cut')
		add('Copy', lambda:widget.event_generate('<<Copy>>'), selected, 'copy')
		add('Paste', lambda:widget.event_generate('<<Paste>>'), editable and clipboard, 'paste')
		add('Delete selection', lambda:widget.delete('sel.first', 'sel.last'), editable and selected)
		menu.add_separator()
		if self.projected:
			undo, redo = bool(session.document.undo_stack), bool(session.document.redo_stack)
			undo_command, redo_command = session.undo, session.redo
		else:
			undo, redo = (widget.tk.getboolean(widget.tk.call(widget._w, 'edit', action)) for action in ('canundo', 'canredo'))
			undo_command, redo_command = widget.edit_undo, widget.edit_redo
		add('Undo', undo_command, editable and undo, 'undo')
		add('Redo', redo_command, editable and redo, 'redo')
		add('Select all', lambda:widget.tag_add('sel','1.0','end-1c'), ready, 'select_all')
		if editable and selected:
			from tyx.ui.editor.indentation import indent_widget
			menu.add_separator()
			add('Indent selection', lambda:indent_widget(widget), shortcut='indent')
			add('Unindent selection', lambda:indent_widget(widget, True), shortcut='outdent')

		if ready:
			self.context_actions(index, add, menu)
		if self.projected and not readonly:
			menu.add_separator()
			add('Find and replace…', root.show_find, shortcut='find')
		return menu.tk_popup(event.x_root, event.y_root)

	def context_actions(self, index: _tkinter.Tcl_Obj|str, add: Callable[..., None], menu: Menu) -> None:
		"""Populate context-sensitive editing and navigation menu actions.

		Parameters
		----------
		index : _tkinter.Tcl_Obj | str
			Index identifying the requested item or source position.
		add : Callable[..., None]
			Add used by this operation.
		menu : Menu
			Menu receiving the generated actions or state updates.
		"""
		widget, session, root = self.widget, self.session, self.root
		if self.projected:
			document = session.document
			source, syntax, offset = document.text, document.index, widget.source_offset(index)
		else:
			from tyx.core.syntax import Index
			source = widget.get('1.0', 'end-1c')
			syntax, offset = Index(source, code=True), len(widget.get('1.0', index))
		reference = next((ref for ref in syntax.references if ref.start <= offset < ref.end), None)
		label_or_reference = reference or next((label for label in syntax.labels if label.start <= offset < label.end), None)
		if label_or_reference is not None:
			from tyx.core.lexing import valid_label_name
			name = label_or_reference.name
			value = '@'+name if valid_label_name(name) else '#ref(<'+name+'>)'
			def copy_reference() -> None:
				"""Copy the reference."""
				widget.clipboard_clear();widget.clipboard_append(value)
			menu.add_separator()
			add('Copy as Reference', copy_reference)
		if reference is not None:
			target = None
			if self.projected:
				label = next((label for label in syntax.labels if label.name == reference.name), None)
				if label is not None:target = lambda:session.navigate_source(label.start, label.end)
			if target is None:
				from tyx.core.project import Location
				for doc in root.project_documents:
					label = next((label for label in doc.index.labels if label.name == reference.name), None)
					if label is not None:
						location = Location(doc, label)
						target = lambda:root.navigate_location(location)
						break
			menu.add_separator()
			add('Jump to definition', target or (lambda:None), target is not None and root.references_available())
		if not self.projected:return
		component = next((span for span in syntax.components if span.start <= offset < span.end), None)
		if component is not None:
			name = {'equation':'equation', 'figure':'figure', 'custom_command':'command'}[component.kind]
			menu.add_separator()
			def edit() -> None:
				"""Edit the context actions."""
				if session.source_mode.get():
					session.source_mode.set(False);session.toggle_source()
				session.open_component(component)
			add('Edit '+name, edit, session.draft is None and session.other_view_draft() is None)
			def copy_source() -> None:
				"""Copy the source."""
				widget.clipboard_clear();widget.clipboard_append(source[component.start:component.end])
			add('Copy '+name+' source', copy_source)
			if component.kind == 'figure':
				figure = next((item for item in syntax.figures if item.span == component), None)
				if figure is not None and figure.label is not None:
					from tyx.core.lexing import valid_label_name
					label_name = figure.label.name
					reference_text = '@'+label_name if valid_label_name(label_name) else '#ref(<'+label_name+'>)'
					def copy_figure_reference() -> None:
						"""Copy the figure reference."""
						widget.clipboard_clear();widget.clipboard_append(reference_text)
					add('Copy Reference', copy_figure_reference)
		elif getattr(session, 'spell_readonly', False):
			menu.add_separator()
			add('Edit enclosing block', session.open_component)

	def destroyed(self, event: tk.Event) -> None:
		"""Release the editor menu after its owning widget is destroyed.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget is self.widget:self.close()

	def projection_changed(self, event: tk.Event | None=None) -> None:
		"""Handle changes to the projection.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.menu is not None and self.menu.winfo_ismapped():self.menu.unpost()

	def close(self) -> None:
		"""Close the editor menu and release its resources."""
		if self.closed:return
		self.closed = True
		menu, self.menu = self.menu, None
		if menu is not None:
			try:
				if menu.winfo_exists():menu.destroy()
			except tk.TclError:pass


def component_menu(widget: tk.Widget, editor: WritingText) -> None:
	"""Route a folded image/frame to the containing document's context menu.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	editor : WritingText
		Document editor providing source-to-widget position mapping.
	"""
	if isinstance(widget, tk.Text) or getattr(widget, 'is_menu_model', False):return
	if widget.winfo_class() in ('Frame','TFrame','Label','TLabel','Canvas'):
		widget.bind('<Button-3>', editor.editor_menu.popup)
	for child in widget.winfo_children():component_menu(child, editor)
