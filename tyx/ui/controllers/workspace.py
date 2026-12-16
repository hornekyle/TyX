"""Coordinate document membership, tabs and pane lifecycle."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.components.body_preview
	import tyx.ui.components.fragments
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
from tkinter import ttk


from tyx.ui.workspace.view import DocumentTab
from tyx.ui.components.blocks import InlineBlock
from tyx.ui.components.arguments import ArgumentField


if TYPE_CHECKING:
	from tyx.ui.app import Application

class WorkspaceController:
	"""Coordinate open documents and their independently editable views."""

	def __init__(self, app: Application) -> None:
		"""Initialize the workspace controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		from tyx.application.workspace import DocumentWorkspace
		self.app = app
		self.model = DocumentWorkspace[DocumentTab]()
		self.code_preview_timer: str | None = None
		self.drag_tab: DocumentTab | None = None
		self.drag_origin=(0,0)
		self.dragging_tab=False

	def document_changed(self,tab: DocumentTab,cursor: int=0,*,preserve_cursor_positions: bool=False) -> None:
		"""Handle changes to the document.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		cursor : int, optional
			Parser position or token cursor used to read source.
		preserve_cursor_positions : bool, optional
			Whether to enable preserve cursor positions for this operation.
		"""
		owner=tab.owner_doc;document=owner.document;document.inline_commands=self.app.inline_commands
		fast=True
		for view in list(owner.views):
			position=cursor if view is tab else view.editor.source_offset('insert')
			if not preserve_cursor_positions and view is not tab and document.last_edit is not None and document.last_edit[0] is view.editor._source:
				for start,end,value in sorted(document.last_edit[2],reverse=True):
					if position>=end:position+=len(value)-(end-start)
					elif position>start:position=start+len(value)
			fast=view.editor.project(min(position,len(document.text))) and fast
		if not fast:self.app.queue_rendering()
		if document.code_context_edit:self.schedule_code_previews()
		if self.tab_title(owner)!=getattr(owner,'_tab_title',None):self.app.update_tab_titles()
		if owner is self.app.active_tab:
			if fast and not self.app.references.index_pending and document in self.app.project_documents:self.app.shift_navigation(document)
			else:self.app.refresh_index()
			self.app.update_reference_access()

	def schedule_code_previews(self) -> None:
		"""Coalesce declaration edits before refreshing dependent preview contexts."""
		if self.code_preview_timer is not None:self.app.after_cancel(self.code_preview_timer)
		def refresh_code_previews() -> None:
			"""Refresh the code previews."""
			self.code_preview_timer=None
			if getattr(self.app,'_closing',False):return
			self.app.refresh_equation_previews()
			self.app.refresh_figure_previews()
		self.code_preview_timer=self.app.after(350,refresh_code_previews)

	def close(self) -> None:
		"""Cancel pending context refreshes before the interpreter shuts down."""
		if self.code_preview_timer is not None:
			self.app.after_cancel(self.code_preview_timer)
			self.code_preview_timer=None

	def update_tab_bar(self) -> None:
		"""Hide the notebook's tab strip for one document, preserving its page."""
		# Use the Tcl command rather than theme_use()'s namespace-relative eval:
		# source edits can arrive from inside tk::TextInsert.
		theme = self.app.tk.call("ttk::style", "theme", "use")
		if theme not in getattr(self.app, '_tab_strip_themes', set()):
			# The notebook supplies tabs only; its client border would outline an
			# empty page beneath the strip. Keep this local to the file toolbar.
			self.app.style.layout('FileTabs.TNotebook', [])
			self.app.style.configure('FileTabs.TNotebook',borderwidth=0,padding=0)
			self.app.style.layout('SingleDocument.FileTabs.TNotebook.Tab', [])
			self.app.style.configure('SingleDocument.FileTabs.TNotebook',tabmargins=0)
			self.app._tab_strip_themes = getattr(self.app, '_tab_strip_themes', set()) | {theme}
		style = 'SingleDocument.FileTabs.TNotebook' if len(self.app.tabs) == 1 else 'FileTabs.TNotebook'
		if self.app.notebook.cget('style') != style or getattr(self.app, '_tab_strip_theme', None) != theme:
			self.app.notebook.configure(style=style)
		self.app._tab_strip_theme = theme

	def tab_title(self, tab: DocumentTab) -> str:
		"""Compute the visible title without touching unrelated tabs or views.

		Parameters
		----------
		tab : DocumentTab
			Document whose dirty or external-change state may have changed.

		Returns
		-------
		str
			Current notebook label.
		"""
		return ('* ' if tab.document.dirty or tab.session.archive is not None and tab.session.archive.dirty else '')+tab.session.display_name+(' [disk]' if tab.external_change is not None else '')+self.app.git_status.tab_marker(tab)+'  ×'

	def update_tab_titles(self) -> None:
		"""Update the tab titles."""
		self.app.update_tab_bar()
		for tab in self.app.tabs:
			name = tab.session.display_name
			label = self.tab_title(tab)
			if getattr(tab, '_tab_title', None) != label:
				self.app.notebook.tab(tab.frame,text=label,image=tab.identity_photo,compound='left'); tab._tab_title = label
			for view in tab.views:
				if hasattr(view,'identity_tooltip'):view.identity_tooltip.text=f'{name if tab.session.archive is not None else tab.document.path or name} · document {tab.identity_number+1}'
		name = self.app.active_tab.session.display_name
		label = f"{'* ' if self.app.document.dirty or self.app.active_tab.session.archive is not None and self.app.active_tab.session.archive.dirty else ''}{name}{' [disk]' if self.app.active_tab.external_change is not None else ''} — TyX"
		if getattr(self.app, '_window_title', None) != label:
			self.app.title(label); self.app._window_title = label

	def active_session(self) -> tyx.ui.components.fragments.FragmentSession|DocumentTab:
		"""Return the active session for the workspace controller.

		Returns
		-------
		tyx.ui.components.fragments.FragmentSession | DocumentTab
			The active session for the workspace controller.
		"""
		widget = self.app.command_focus()
		last = self.app.last_session if any(self.app.last_session is item for item in self.app.sessions()) else self.app.active_view
		while widget is not None:
			if hasattr(widget, "editor_session"):
				session = widget.editor_session
				if session is self.app.active_view and isinstance(self.app.draft, InlineBlock) and not isinstance(self.app.command_focus(), (tk.Entry, ttk.Entry)) and not (isinstance(self.app.draft, ArgumentField) and self.app.command_focus() is self.app.draft.arguments_text):
					return last
				return session if any(session is item for item in self.app.sessions()) else last
			widget = getattr(widget, "master", None)
		return last

	def activate_tab(self,tab: DocumentTab,view: DocumentTab | None=None,*,refresh_navigation: bool=True) -> None:
		"""Activate the tab.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		view : DocumentTab | None, optional
			View displaying the document or resource.
		refresh_navigation : bool, optional
			Whether to enable refresh navigation for this operation.
		"""
		tab=tab.owner_doc
		view=view or self.app.workspace.show_document(tab)
		leaf=next((leaf for leaf in self.app.workspace.leaves() if leaf.view is view),None)
		if leaf is not None:self.app.workspace.active=leaf
		if view is not self.app.active_view:
			self.app.active_view.document._group=None;view.document._group=None
			if self.app.zoom_timer is not None:self.app.after_cancel(self.app.zoom_timer);self.app.zoom_timer=None
			if self.app.reference_ready_timer is not None:self.app.after_cancel(self.app.reference_ready_timer);self.app.reference_ready_timer=None
			self.app.active_tab=tab;self.app.active_view=view;self.app.last_session=view
			self.app.zoom_wheel_remainder=0.0;self.app.navigation_token+=1
		self.app.notebook.select(tab.frame)
		self.app.git_status.context_changed()
		history=self.app.dock_host.panels.get('git_history')
		if history is not None:history.context_changed()
		if tab.session.archive is not None:self.app.dock_host.ensure_panel('archive').select_path(tab.document.path)
		self.app.workspace.highlight_active_toolbar()
		self.app.view_menu.entryconfigure(self.app.source_menu_index,variable=view.source_mode)
		self.app.zoom_value.set(view.zoom);self.app.zoom_text.set(f'{view.zoom}%')
		self.app.update_tab_titles()
		if refresh_navigation:self.app.refresh_index()
		else:self.app.files.sync_watches()
		self.app.update_reference_access()
		if hasattr(self.app, 'selection_status'):self.app.selection_status.reset()
		readonly=tab.document.read_only
		for name in ('Save','Equation','Figure','Inline command','Spell check','Build'):
			if name in self.app.toolbar_buttons:self.app.toolbar_buttons[name].state(['disabled'] if readonly else ['!disabled'])
		self.app.toolbar_buttons['Build'].state(['!disabled'] if self.app.builds.can_build(view) else ['disabled'])
		self.app.zoom_slider.state(['disabled'] if readonly else ['!disabled'])
		for menu in (self.app.edit_menu,self.app.insert_menu):
			for index,item in enumerate(menu.items):
				if item['type']=='separator' or item.get('label')=='Preferences…':continue
				menu.entryconfigure(index,state='disabled' if readonly else 'normal')
		for name in ('Equation','Figure','Inline command','Reference'):
			if not view.typst_commands:self.app.toolbar_buttons[name].state(['disabled'])
		if not view.typst_commands:
			for index,item in enumerate(self.app.insert_menu.items):
				if item.get('label') not in ('Heading','Table'):self.app.insert_menu.entryconfigure(index,state='disabled')
		source_disabled=readonly or not view.supports_source_mode
		self.app.view_menu.entryconfigure(self.app.source_menu_index,state='disabled' if source_disabled else 'normal')


	def select_tab(self,event: tk.Event | None=None) -> None:
		"""Select the tab.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		selected = self.app.notebook.select()
		if selected==str(self.app.active_tab.frame):return
		for tab in self.app.tabs:
			if str(tab.frame)==selected:
				self.app.activate_tab(tab)
				break

	def click_tab_close(self,event: tk.Event) -> str | None:
		"""Return the click tab close for the workspace controller.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The click tab close for the workspace controller.
		"""
		try:
			index = self.app.notebook.index(f'@{event.x},{event.y}')
			# The trailing × has its own hit area, independent of tab-title width.
			x = event.x
			while x<self.app.notebook.winfo_width():
				try: same = self.app.notebook.index(f'@{x},{event.y}')==index
				except tk.TclError: break
				if not same: break
				x += 1
			if x-event.x <= 22:
				self.app.activate_tab(self.app.tabs[index]); self.app.close_tab(); return 'break'
		except tk.TclError: pass
		return None

	def tab_press(self, event: tk.Event) -> str | None:
		"""Return the tab press for the workspace controller.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The tab press for the workspace controller.
		"""
		self.tab_release()
		if self.click_tab_close(event)=='break':return 'break'
		try:position=self.app.notebook.index(f'@{event.x},{event.y}')
		except tk.TclError:return None
		self.drag_tab=self.app.tabs[position];self.drag_origin=(event.x,event.y)
		return None

	def tab_motion(self, event: tk.Event) -> str | None:
		"""Return the tab motion for the workspace controller.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The tab motion for the workspace controller.
		"""
		tab=self.drag_tab
		if tab is None or tab not in self.app.tabs:return None
		if not self.dragging_tab and abs(event.x-self.drag_origin[0])+abs(event.y-self.drag_origin[1])<5:return None
		self.dragging_tab=True
		try:position=self.app.notebook.index(f'@{event.x},{event.y}')
		except tk.TclError:return 'break'
		if self.app.tabs.index(tab)!=position:
			self.model.move(tab.session,position)
			self.app.notebook.insert(position,tab.frame)
		return 'break'

	def tab_release(self, event: tk.Event | None=None) -> None:
		"""Finish a tab drag and retain the resulting document order.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		self.drag_tab=None;self.dragging_tab=False

	def middle_close_tab(self,event: tk.Event) -> None:
		"""Close the tab under a middle-button click.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		try: index = self.app.notebook.index(f'@{event.x},{event.y}')
		except tk.TclError: return
		self.app.activate_tab(self.app.tabs[index]); self.app.close_tab()

	def new(self) -> str:
		"""Create the workspace controller.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		tab = DocumentTab(self.app)
		self.model.add(tab.session); tab.attach(self.app.notebook,project=False)
		self.app.activate_tab(tab,refresh_navigation=False); self.app.document_changed(tab)
		tab.editor.focus_set()
		return 'break'

	def close_tab(self) -> str:
		"""Close the tab.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if not self.app.confirm_discard():return 'break'
		return self.discard_tab(self.app.active_tab)

	def discard_tab(self, tab: DocumentTab) -> str:
		"""Remove a tab whose edits have already been confirmed for disposal.

		Parameters
		----------
		tab : DocumentTab
			Document removed by closing or an authorized archive deletion.

		Returns
		-------
		str
			Tk propagation stop marker.
		"""
		index=self.app.tabs.index(tab)
		self.tab_release()
		self.model.remove(tab.session);self.app.notebook.forget(tab.frame)
		if not self.app.tabs:
			replacement=DocumentTab(self.app);self.model.add(replacement.session);replacement.attach(self.app.notebook)
		else:replacement=self.app.tabs[min(index,len(self.app.tabs)-1)]
		self.app.workspace.remove_document(tab,replacement)
		view=self.app.workspace.active.view
		self.app.activate_tab(view.owner_doc,view=view);tab.destroy();self.app.queue_rendering()
		return 'break'
