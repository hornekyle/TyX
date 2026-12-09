"""Construct the main window, menus, toolbars and docks."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.menus import Menu


import tkinter as tk
from tkinter import ttk


from tyx.settings.zoom import MIN_ZOOM, MAX_ZOOM
from tyx.ui.toolbar import toolbar_icons, Tooltip
from tyx.ui.panels.docking import DockHost
from tyx.ui.panels.navigation import NavigationPanel, BuildOutputPanel
from tyx.ui.panels.find import FindPanel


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
		"""Return the setup menu for the main window layout."""
		if hasattr(self.app,"menu_widget"): self.app.menu_widget.destroy()
		from tyx.ui.menus import Menu, MenuBar
		menu = self.app.menu_widget = MenuBar(self.app)
		children=self.app.pack_slaves()
		menu.pack(fill='x',before=children[0]) if children else menu.pack(fill='x')
		file = self.app.file_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="File", menu=file)
		file.add_command(label='New',command=self.app.new)
		file.add_command(label='New archive project…',command=self.app.files.archives.new_project)
		file.add_separator()
		file.add_command(label='Open…',command=self.app.open)
		self.app.recent_menu=Menu(file,tearoff=False)
		file.add_cascade(label='Open Recent',menu=self.app.recent_menu)
		file.add_command(label='Review Disk Version…',command=lambda:self.app.review_disk(self.app.active_tab))
		file.add_command(label='Reload from Disk',command=lambda:self.app.reload_disk(self.app.active_tab))
		file.add_separator()
		file.add_command(label='Import LyX…',command=self.app.files.import_lyx)
		file.add_separator()
		file.add_command(label='Save',command=self.app.save)
		file.add_command(label='Save as…',command=self.app.save_as)
		file.add_command(label='Save all',command=self.app.save_all)
		file.add_separator()
		file.add_command(label='Close tab',command=self.app.close_tab)
		file.add_command(label='Exit',command=self.app.close)
		self.app.refresh_recent_menu()

		edit = self.app.edit_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="Edit", menu=edit)
		edit.add_command(label="Undo", command=self.app.undo, accelerator="Ctrl+Z")
		edit.add_command(label="Redo", command=self.app.redo, accelerator="Ctrl+Y")
		edit.add_command(label='Find and replace…',command=self.app.show_find,accelerator='Ctrl+H')
		for label, event in (("Cut", "<<Cut>>"), ("Copy", "<<Copy>>"), ("Paste", "<<Paste>>"), ("Select all", "<<SelectAll>>")):
			edit.add_command(label=label, command=lambda e=event: self.app.clipboard_command(e))
		insert = self.app.insert_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="Insert", menu=insert)
		insert.add_command(label="Display equation", command=self.app.insert_equation, accelerator="Ctrl+E")
		insert.add_command(label="Inline equation", command=lambda: self.app.insert_equation(False))
		insert.add_command(label="Heading", command=lambda:self.app.active_view.insert_heading())
		insert.add_command(label="Figure object", command=lambda: self.app.active_session().insert_blank_figure())
		insert.add_command(label="Table", command=lambda:self.app.active_view.insert_table())
		insert.add_command(label="Reference…", command=self.app.pick_reference, accelerator="Ctrl+R")
		commands=Menu(insert,tearoff=False)
		commands.postcommand=lambda:self.populate_inline_commands(commands,self.command_editor())
		self.insert_command_menu=commands
		self.populate_inline_commands(commands)
		insert.add_cascade(label="Inline commands",menu=commands)
		view = Menu(menu, tearoff=False)
		menu.add_cascade(label="View", menu=view)
		view.add_checkbutton(label="Source view", variable=self.app.source_mode, command=self.app.toggle_source)
		view.add_command(label='Split Horizontally',command=lambda:self.app.workspace.split('vertical'))
		view.add_command(label='Split Vertically',command=lambda:self.app.workspace.split('horizontal'))
		view.add_checkbutton(label="Show toolbar", variable=self.app.toolbar_visible, command=self.app.toggle_toolbar)
		view.add_checkbutton(label="Lock toolbar location",variable=self.app.toolbar_location_locked,command=lambda:self.app.toolbar_dock.lock_changed())
		view.add_command(label="Refresh equation images", command=self.app.refresh_images)
		view.add_command(label='Document statistics…', command=self.app.show_statistics)
		view.add_command(label='Reading level…', command=self.app.show_reading_level)
		self.app.view_menu = view
		self.app.source_menu_index = 0
		panels = Menu(view,tearoff=False)
		view.add_cascade(label='Panels',menu=panels)
		for name,title in (('references','References'),('outline','Document outline'),('build_output','Build output'),('find_replace','Find and replace'),('archive','Archive contents')):
			panels.add_command(label='Show '+title,command=lambda key=name: self.app.show_find() if key=="find_replace" else self.app.show_panel(key))
		edit.add_separator()
		edit.add_command(label='Preferences…',command=self.app.show_preferences)
		build = Menu(menu,tearoff=False)
		menu.add_cascade(label='Build',menu=build)
		build.add_command(label='Build document',command=self.app.build_document,accelerator='F5')
		build.add_command(label='Stop build',command=self.app.builds.stop)
		build.add_command(label='Build archive with python-typst',command=self.app.builds.build_archive)
		configurations=Menu(build,tearoff=False);build.add_cascade(label='Configuration',menu=configurations)
		self.app.builds.create_configuration_menu(configurations)
		help_menu = Menu(menu, tearoff=False)
		menu.add_cascade(label="Help", menu=help_menu)
		help_menu.add_command(label="Instructions", command=self.app.help)
		import sys
		help_menu.add_command(label='Install…',command=self.app.install_application,state='normal' if sys.platform in ('linux','win32') else 'disabled')
		help_menu.add_command(label='Uninstall…',command=self.app.uninstall_application,state='normal' if sys.platform in ('linux','win32') else 'disabled')
		help_menu.add_command(label="About", command=self.app.show_about)
		# Reflect remapped keys in every menu accelerator.
		labels={'Reading level…':'reading_level','Document statistics…':'statistics','Split Horizontally':'split_horizontal','Split Vertically':'split_vertical','Review Disk Version…':'disk_review','Reload from Disk':'disk_reload','New':'new','Open…':'open','Save':'save','Save as…':'save_as','Save all':'save_all','Close tab':'close_tab','Exit':'quit','Undo':'undo','Redo':'redo','Cut':'cut','Copy':'copy','Paste':'paste','Select all':'select_all','Find and replace…':'find','Display equation':'equation','Inline equation':'inline_equation','Figure object':'figure','Reference…':'reference','Source view':'source','Refresh equation images':'refresh','Preferences…':'preferences','Build document':'build','Instructions':'help','Install…':'install','Heading':'heading','Table':'table','Stop build':'stop_build','Show References':'references_panel','Show Document outline':'outline_panel','Show Build output':'build_panel','Show Find and replace':'find_panel'}
		for submenu in (file,edit,insert,view,panels,build,help_menu):
			for index in range((submenu.index('end') or 0)+1):
				if submenu.type(index) in ('command','checkbutton'):
					action=labels.get(submenu.entrycget(index,'label'))
					if action:submenu.entryconfigure(index,accelerator=self.app.shortcuts.label(action))

		if hasattr(self.app,'global_menu'):self.app.global_menu.set_menu(self.app.menu_widget)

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
		for name,title in (('references','References'),('outline','Document outline')):
			panel = NavigationPanel(self.app.dock_host,name,title)
			panel.dock(self.app.preferences.docks[name],persist=False)
		self.app.build_panel = BuildOutputPanel(self.app.dock_host)
		self.app.build_panel.dock(self.app.preferences.docks['build_output'],persist=False)
		self.app.find_panel = FindPanel(self.app.dock_host)
		self.app.find_panel.dock(self.app.preferences.docks['find_replace'],persist=False)
		from tyx.ui.panels.archive import ArchivePanel
		archive_panel=ArchivePanel(self.app.dock_host)
		archive_panel.dock(self.app.preferences.docks['archive'],persist=False)
		self.app.tree = self.app.dock_host.panels['references'].tree
		self.app.goto_button = self.app.dock_host.panels['references'].goto_button
		self.app.label_button = self.app.dock_host.panels['references'].label_button
