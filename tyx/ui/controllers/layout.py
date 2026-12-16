"""Construct the main window, menus, toolbars and docks."""
from __future__ import annotations
from typing import TYPE_CHECKING
from collections.abc import Callable, Sequence

if TYPE_CHECKING:
	from tyx.ui.menus import Menu, MenuBar


import tkinter as tk
from tkinter import ttk


from tyx.settings.zoom import MIN_ZOOM, MAX_ZOOM
from tyx.ui.toolbar import toolbar_icons, Tooltip
from tyx.ui.panels.docking import DockHost, DockPanel
from tyx.ui.panels.navigation import NavigationPanel


if TYPE_CHECKING:
	from tyx.ui.app import Application

class MainWindowLayout:
	"""Construct the main menus and docked workspace."""

	def __init__(self, app: Application) -> None:
		"""Initialize the main window layout.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app = app
		self.inline_command_menu: Menu | None = None
		self.inline_command_editor: tk.Text | None = None

	def setup_menu(self) -> None:
		"""Build main menus from commands and attach desktop menu export."""
		if hasattr(self.app, 'menu_widget'):
			self.app.menu_widget.destroy()
		from tyx.ui.menus import MenuBar
		menu = self.app.menu_widget = MenuBar(self.app)
		children = self.app.pack_slaves()
		menu.pack(fill='x', before=children[0]) if children else menu.pack(fill='x')
		self._setup_file_menu(menu)
		self._setup_edit_menu(menu)
		self._setup_insert_menu(menu)
		self._setup_view_menu(menu)
		self._setup_build_menu(menu)
		from tyx.ui.menus import Menu
		git_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label='Git', menu=git_menu)
		git_menu.add_command(label='Git Panel', command=lambda: self.app.show_panel('git'))
		git_menu.add_command(label='Git History', command=lambda: self.app.show_panel('git_history'))
		git_menu.add_command(label='Refresh Status', command=lambda: self.app.git_status.refresh())
		git_menu.add_separator()
		git_menu.add_command(label='Commit Current File…', command=lambda: (self.app.show_panel('git'), self.app.git_panel.commit_current()))
		git_menu.add_command(label='Commit Selected Files…', command=lambda: (self.app.show_panel('git'), self.app.git_panel.commit_selected()))
		git_menu.add_separator()
		git_menu.add_command(label='Repository Information…', command=lambda: self.app.git_panel.repository_information())
		git_menu.add_command(label='Initialize Embedded Repository…', command=lambda: self.app.git_panel.initialize_repository())
		self._setup_help_menu(menu)
		if hasattr(self.app, 'global_menu'):
			self.app.global_menu.set_menu(menu)

	def _add_menu_commands(self, menu: Menu, entries: Sequence[tuple[str, str | None, Callable[[], object], str] | None]) -> None:
		"""Populate ordered commands with their shortcut action identifiers.

		Parameters
		----------
		menu : Menu
			Menu receiving commands and separators.
		entries : sequence of tuple or None
			Label, action, callback and state records; None adds a separator.
		"""
		for entry in entries:
			if entry is None:
				menu.add_separator()
				continue
			label, action, callback, state = entry
			menu.add_command(label=label, command=callback, state=state,
				accelerator=self.app.shortcuts.label(action) if action else '')

	def _setup_file_menu(self, menu: MenuBar) -> None:
		"""Build the file menu and its dynamic submenus.

		Parameters
		----------
		menu : MenuBar
			Menu bar that owns this menu.
		"""
		from tyx.ui.menus import Menu
		file = self.app.file_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="File", menu=file)
		self._add_menu_commands(file, (
			('New', 'new', self.app.new, 'normal'),
			('New archive project…', None, self.app.files.archives.new_project, 'normal'),
			None,
			('Open…', 'open', self.app.open, 'normal'),
		))
		self.app.recent_menu=Menu(file,tearoff=False)
		file.add_cascade(label='Open Recent',menu=self.app.recent_menu)
		self._add_menu_commands(file, (
			('Review Disk Version…', 'disk_review', lambda: self.app.review_disk(self.app.active_tab), 'normal'),
			('Reload from Disk', 'disk_reload', lambda: self.app.reload_disk(self.app.active_tab), 'normal'),
			None,
			('Import LyX…', None, self.app.files.import_lyx, 'normal'),
			None,
			('Save', 'save', self.app.save, 'normal'),
			('Save as…', 'save_as', self.app.save_as, 'normal'),
			('Save all', 'save_all', self.app.save_all, 'normal'),
			None,
			('Close tab', 'close_tab', self.app.close_tab, 'normal'),
			('Exit', 'quit', self.app.close, 'normal'),
		))
		self.app.refresh_recent_menu()

	def _setup_edit_menu(self, menu: MenuBar) -> None:
		"""Build the edit menu and its dynamic submenus.

		Parameters
		----------
		menu : MenuBar
			Menu bar that owns this menu.
		"""
		from tyx.ui.menus import Menu
		edit = self.app.edit_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="Edit", menu=edit)
		self._add_menu_commands(edit, (
			('Undo', 'undo', self.app.undo, 'normal'),
			('Redo', 'redo', self.app.redo, 'normal'),
			('Find and replace…', 'find', self.app.show_find, 'normal'),
		))
		self._add_menu_commands(edit, tuple(
			(label, action, lambda e=event: self.app.clipboard_command(e), 'normal')
			for label, action, event in (('Cut', 'cut', '<<Cut>>'), ('Copy', 'copy', '<<Copy>>'),
				('Paste', 'paste', '<<Paste>>'), ('Select all', 'select_all', '<<SelectAll>>'))
		))
		self._add_menu_commands(edit, (
			None,
			('Preferences…', 'preferences', self.app.show_preferences, 'normal'),
		))

	def _setup_insert_menu(self, menu: MenuBar) -> None:
		"""Build the insert menu and its dynamic submenus.

		Parameters
		----------
		menu : MenuBar
			Menu bar that owns this menu.
		"""
		from tyx.ui.menus import Menu
		insert = self.app.insert_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="Insert", menu=insert)
		self._add_menu_commands(insert, (
			('Display equation', 'equation', self.app.insert_equation, 'normal'),
			('Inline equation', 'inline_equation', lambda: self.app.insert_equation(False), 'normal'),
			('Heading', 'heading', lambda: self.app.active_view.insert_heading(), 'normal'),
			('Figure object', 'figure', lambda: self.app.active_session().insert_blank_figure(), 'normal'),
			('Table', 'table', lambda: self.app.active_view.insert_table(), 'normal'),
			('Reference…', 'reference', self.app.pick_reference, 'normal'),
		))
		commands=Menu(insert,tearoff=False)
		commands.postcommand=lambda:self.populate_inline_commands(commands,self.command_editor())
		self.insert_command_menu=commands
		self.populate_inline_commands(commands)
		insert.add_cascade(label="Inline commands",menu=commands)

	def _setup_view_menu(self, menu: MenuBar) -> None:
		"""Build the view menu and its dynamic submenus.

		Parameters
		----------
		menu : MenuBar
			Menu bar that owns this menu.
		"""
		from tyx.ui.menus import Menu
		view = Menu(menu, tearoff=False)
		menu.add_cascade(label="View", menu=view)
		view.add_checkbutton(label="Source view", accelerator=self.app.shortcuts.label("source"), variable=self.app.source_mode, command=self.app.toggle_source)
		self._add_menu_commands(view, (
			('Split Horizontally', 'split_horizontal', lambda: self.app.workspace.split('vertical'), 'normal'),
			('Split Vertically', 'split_vertical', lambda: self.app.workspace.split('horizontal'), 'normal'),
		))
		view.add_checkbutton(label="Show toolbar", variable=self.app.toolbar_visible, command=self.app.toggle_toolbar)
		view.add_checkbutton(label="Lock toolbar location",variable=self.app.toolbar_location_locked,command=lambda:self.app.toolbar_dock.lock_changed())
		self._add_menu_commands(view, (
			('Refresh equation images', 'refresh', self.app.refresh_images, 'normal'),
			('Document statistics…', 'statistics', self.app.show_statistics, 'normal'),
			('Reading level…', 'reading_level', self.app.show_reading_level, 'normal'),
		))
		self.app.view_menu = view
		self.app.source_menu_index = 0
		panels = Menu(view,tearoff=False)
		view.add_cascade(label='Panels',menu=panels)
		self._add_menu_commands(panels, tuple(
			('Show '+title, action, lambda key=name: self.app.show_find() if key == 'find_replace' else self.app.show_panel(key), 'normal')
			for name, title, action in (
				('references', 'References', 'references_panel'),
				('outline', 'Document outline', 'outline_panel'),
				('build_output', 'Build output', 'build_panel'),
				('find_replace', 'Find and replace', 'find_panel'),
				('archive', 'Archive contents', None),
				('git', 'Git', None),
				('git_history', 'Git History', None),
			)
		))

	def _setup_build_menu(self, menu: MenuBar) -> None:
		"""Build the build menu and its dynamic submenus.

		Parameters
		----------
		menu : MenuBar
			Menu bar that owns this menu.
		"""
		from tyx.ui.menus import Menu
		build = Menu(menu,tearoff=False)
		menu.add_cascade(label='Build',menu=build)
		self._add_menu_commands(build, (
			('Build document', 'build', self.app.build_document, 'normal'),
			('Stop build', 'stop_build', self.app.builds.stop, 'normal'),
			('Build archive', None, self.app.builds.build_archive, 'normal'),
		))
		configurations=Menu(build,tearoff=False);build.add_cascade(label='Configuration',menu=configurations)
		self.app.builds.create_configuration_menu(configurations)

	def _setup_help_menu(self, menu: MenuBar) -> None:
		"""Build the help menu and its dynamic submenus.

		Parameters
		----------
		menu : MenuBar
			Menu bar that owns this menu.
		"""
		from tyx.ui.menus import Menu
		help_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="Help", menu=help_menu)
		self._add_menu_commands(help_menu, (
			('Instructions', 'help', self.app.help, 'normal'),
		))
		import sys
		self._add_menu_commands(help_menu, (
			('Install…', 'install', self.app.install_application, 'normal' if sys.platform in ('linux', 'win32') else 'disabled'),
			('Uninstall…', None, self.app.uninstall_application, 'normal' if sys.platform in ('linux', 'win32') else 'disabled'),
			('About', None, self.app.show_about, 'normal'),
		))

	def remember_inline_command_editor(self, event: tk.Event) -> None:
		"""Remember the inline command editor.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		widget=self.app.command_focus()
		self.inline_command_editor=widget if isinstance(widget,tk.Text) else None

	def show_inline_commands(self) -> None:
		"""Offer the configured inline commands at the current editor cursor."""
		from tyx.ui.menus import Menu
		editor=self.inline_command_editor or self.app.command_focus()
		self.inline_command_editor=None
		if not isinstance(editor,tk.Text) or not editor.winfo_exists() or not hasattr(editor,'editor_session') or getattr(editor.editor_session,'spell_readonly',False):
			editor=self.app.active_session().editor
		if self.inline_command_menu is not None:self.inline_command_menu.destroy()
		menu=self.inline_command_menu=Menu(self.app,tearoff=False)
		self.populate_inline_commands(menu,editor)
		button=self.app.toolbar_buttons['Inline command']
		menu.tk_popup(button.winfo_rootx(),button.winfo_rooty()+button.winfo_height())

	def command_editor(self) -> tk.Text:
		"""Find the editable field that owned focus before the menu opened.

		Returns
		-------
		tkinter.Text
			Original text field or the active document editor.
		"""
		editor=self.app.command_focus()
		if not isinstance(editor,tk.Text):
			try:editor=self.app.nametowidget(getattr(getattr(self.app,'_menu_session',None),'old_focus',''))
			except (KeyError,tk.TclError):editor=None
		if isinstance(editor,tk.Text) and editor.winfo_exists() and hasattr(editor,'editor_session') and not getattr(editor.editor_session,'spell_readonly',False):return editor
		return self.app.active_session().editor

	def populate_inline_commands(self, menu: Menu, editor: tk.Text | None=None) -> None:
		"""Share the current command list and insertion behavior between menus.

		Parameters
		----------
		menu : Menu
			Toolbar popup or Insert submenu.
		editor : tkinter.Text, optional
			Captured destination; omitted values resolve it when invoked.
		"""
		with menu.batch_update():
			if menu.index('end') is not None:menu.delete(0,'end')
			for name in self.app.inline_commands:
				menu.add_command(label='#'+name,command=lambda name=name,editor=editor:self.insert_inline_command(name,editor if editor is not None else self.command_editor()))
			if not self.app.inline_commands:menu.add_command(label='No inline commands configured',state='disabled')

	def insert_inline_command(self, name: str, editor: tk.Text) -> None:
		"""Insert an empty configured command in the editor captured by the menu.

		Parameters
		----------
		name : str
			Configured command identifier, without a leading hash.
		editor : tkinter.Text
			Original editable field, retained while the menu owns focus.
		"""
		if self.inline_command_menu is not None:self.inline_command_menu.unpost()
		if hasattr(self,'insert_command_menu'):self.insert_command_menu.unpost()
		if name not in self.app.inline_commands or not editor.winfo_exists():return
		editor.focus_set();value='#'+name+'()[]'
		if hasattr(editor,'source_offset'):
			editor.editor_session.insert_text(value)
		else:
			ranges=editor.tag_ranges('sel')
			first,last=ranges if ranges else ('insert','insert')
			editor.edit_separator();editor.replace(first,last,value);editor.edit_separator()

	def setup_widgets(self) -> None:
		"""Return the setup widgets for the main window layout."""
		from tyx.ui.workspace.toolbars import ToolbarDock
		self.app.toolbar_dock=ToolbarDock(self.app)
		toolbar = self.app.toolbar = ttk.Frame(self.app.toolbar_dock.bands['main'], padding=(4, 2))
		toolbar.pack(side="left",fill="x",expand=True)
		self.app.toolbar_icons = toolbar_icons(self.app)
		self.app.toolbar_buttons = {}
		for label, command in (("Open", self.app.open), ("Save", self.app.save), ("Equation", self.app.insert_equation), ("Figure", lambda: self.app.active_session().insert_blank_figure()), ("Inline command", self.show_inline_commands), ("Reference", self.app.pick_reference), ("Build", self.app.build_document)):
			button = ttk.Button(toolbar, text=label, command=command)
			button.pack(side="left", padx=1)
			self.app.toolbar_buttons[label] = button
			Tooltip(button, label)
			if label=='Build':self.app.builds.create_selector(toolbar)
		self.app.toolbar_buttons['Inline command'].bind('<ButtonPress-1>',self.remember_inline_command_editor,add=True)
		spell = ttk.Checkbutton(toolbar, text="Spell check", variable=self.app.spell_enabled, command=lambda: self.app.toggle_spelling(True))
		spell.pack(side="left", padx=2)
		self.app.toolbar_buttons["Spell check"] = spell
		Tooltip(spell, "Spell check")
		self.app.configure_toolbar(persist=False)
		footer = ttk.Frame(self.app)
		footer.pack(side='bottom',fill='x')
		ttk.Label(footer,textvariable=self.app.status,anchor='w',width=1).pack(side='left',fill='x',expand=True)
		ttk.Label(footer,textvariable=self.app.zoom_text,width=5,anchor='e').pack(side='right',padx=3)
		self.app.zoom_slider = ttk.Scale(footer,from_=MIN_ZOOM,to=MAX_ZOOM,variable=self.app.zoom_value,command=self.app.queue_zoom,length=155)
		self.app.zoom_slider.pack(side='right')
		from tyx.ui.editor.selection_status import SelectionStatus
		self.app.selection_status = SelectionStatus(self.app)
		ttk.Label(footer, textvariable=self.app.selection_status.text, anchor='e').pack(side='right', padx=6)
		self.app.dock_host = DockHost(self.app,self.app)
		self.app.dock_host.pack(fill='both',expand=True)
		self.app.notebook = ttk.Notebook(self.app.toolbar_dock.bands['tabs'])
		self.app.notebook.pack(side='left',fill='both',expand=True)
		self.app.toolbar_dock.start()
		from tyx.ui.workspace.layout import ViewWorkspace
		self.app.workspace = ViewWorkspace(self.app.dock_host.center,self.app)
		self.app.workspace.pack(fill='both',expand=True)
		self.app.active_tab.attach(self.app.notebook,project=False)
		self.app.workspace.start(self.app.active_tab)
		self.app.notebook.bind('<<NotebookTabChanged>>',self.app.select_tab)
		self.app.notebook.bind('<<ThemeChanged>>',lambda e:self.app.update_tab_bar(),add=True)
		self.app.notebook.bind('<Button-2>',self.app.middle_close_tab)
		self.app.notebook.bind('<Button-1>',self.app.workspace_controller.tab_press,add=True)
		self.app.notebook.bind('<B1-Motion>',self.app.workspace_controller.tab_motion)
		self.app.notebook.bind('<ButtonRelease-1>',self.app.workspace_controller.tab_release)
		self.app.dock_host.initializing=True
		for name,title in (('references','References'),('outline','Document outline')):
			panel = NavigationPanel(self.app.dock_host,name,title)
			if self.app.preferences.docks[name]!='view':panel.dock(self.app.preferences.docks[name],persist=False)
		def build_panel() -> DockPanel:
			from tyx.ui.panels.navigation import BuildOutputPanel
			return BuildOutputPanel(self.app.dock_host)
		def find_panel() -> DockPanel:
			from tyx.ui.panels.find import FindPanel
			return FindPanel(self.app.dock_host)
		def archive_panel() -> DockPanel:
			from tyx.ui.panels.archive import ArchivePanel
			return ArchivePanel(self.app.dock_host)
		def git_panel() -> DockPanel:
			from tyx.ui.git_dialog import GitPanel
			return GitPanel(self.app.dock_host)
		def git_history() -> DockPanel:
			from tyx.ui.git_history import HistoryPanel
			return HistoryPanel(self.app.dock_host)
		for name,title,factory in (('build_output','Build output',build_panel),('find_replace','Find and replace',find_panel),('archive','Archive contents',archive_panel),('git','Git',git_panel),('git_history','Git History',git_history)):
			self.app.dock_host.register_panel(name,title,factory)
		self.app.workspace.restore_panel_layout(self.app.preferences.view_layout)
		self.app.dock_host.initializing=False
		self.app.dock_host.refresh_edges()
		self.app.tree = self.app.dock_host.panels['references'].tree
		self.app.goto_button = self.app.dock_host.panels['references'].goto_button
		self.app.label_button = self.app.dock_host.panels['references'].label_button
