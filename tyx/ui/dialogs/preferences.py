"""One preferences window for all persistent application settings."""
from __future__ import annotations
from dataclasses import replace
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.app


from tyx.ui.editor.tabulation import apply_tabs, validate_tab_width, MIN_TAB_WIDTH, MAX_TAB_WIDTH

from tyx.ui.icons import IconButton

import tkinter as tk
from tkinter import ttk, font
from tyx.ui.dialogs.prompts import colorchooser, messagebox

from tyx.core.commands import normalize_commands
from tyx.ui.editor.fonts import DEFAULT_FONTS, validate_fonts, monospaced, available_families
from tyx.settings.preferences import Preferences, MAX_RECENT_FILE_LIMIT
from tyx.settings.rendering import MAX_RENDER_THREADS, validate_render_threads
from tyx.ui.editor.colors import COLOR_ROLES, DEFAULT_COLORS, validate_colors, valid_color, text_options
from tyx.settings.zoom import MIN_ZOOM, MAX_ZOOM, ZOOM_STEP
from tyx.ui.dialogs import files as file_dialogs


class PreferencesDialog(tk.Toplevel):
	shortcut_context = "dialog"
	def __init__(self, app: tyx.ui.app.Application, page: str | None=None) -> None:
		"""Initialize the preferences dialog.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		page : str | None, optional
			Page number or page object to display or inspect.
		"""
		super().__init__(app)
		from tyx.ui.themes.surfaces import register_surface
		register_surface(self)
		self.app = app
		self.title('Preferences'); self.transient(app)
		self.geometry('1040x720'); self.minsize(900,600)
		self._initialize_variables()
		notebook = self.notebook = ttk.Notebook(self,style='Preferences.TNotebook'); notebook.pack(fill='both',expand=True,padx=6,pady=6)
		self.pages = {}
		for name in ('Appearance','Editing','Colors','Fonts','Inline commands','Build','Panels','Spelling','Keyboard shortcuts','Configuration Files'):
			frame = ttk.Frame(notebook,padding=8); frame.columnconfigure(1,weight=1)
			notebook.add(frame,text=name); self.pages[name] = frame
		self._build_appearance_page()
		self._build_editing_page()
		self._build_fonts_page()
		self._build_colors_page()
		self._build_commands_page()
		self._build_build_page()
		self._build_panels_page()
		self._build_spelling_page()
		self._build_shortcuts_page()
		from tyx.ui.dialogs.settings_transfer import SettingsTransfer
		self.transfer=SettingsTransfer(self)
		self.error = ttk.Label(self,foreground='#c00000',wraplength=650)
		self.error.pack(fill='x',padx=8)
		buttons = ttk.Frame(self,padding=(6,0,6,6)); buttons.pack(fill='x')
		IconButton(buttons,text='Cancel',command=self.destroy).pack(side='right')
		IconButton(buttons,text='OK',command=lambda: self.apply(True)).pack(side='right',padx=4)
		IconButton(buttons,text='Apply',command=self.apply).pack(side='right')
		notebook.bind('<<NotebookTabChanged>>',self.page_changed,add=True)
		if page in self.pages: notebook.select(self.pages[page])
		self.bind('<Escape>',lambda e: self.destroy())
		self.grab_set()
		self.fit_interface()

	def _initialize_variables(self) -> None:
		"""Initialize dialog variables from the current application settings."""
		app = self.app
		prefs = app.preferences
		self.theme = tk.StringVar(self,value=app.style.theme_use())
		self.toolbar = tk.StringVar(self,value=app.toolbar_display.get())
		self.toolbar_visible = tk.BooleanVar(self,value=app.toolbar_visible.get())
		self.color_vars = {key: tk.StringVar(self,value=value) for key,value in app.editor_colors.items()}
		self.background = self.color_vars['background']
		self.zoom = tk.StringVar(self,value=str(prefs.default_zoom))
		self.recent_file_limit = tk.StringVar(self,value=str(prefs.recent_file_limit))
		self.tab_width = tk.StringVar(self,value=str(prefs.tab_width))
		self.command = tk.StringVar(self,value=prefs.build_command)
		self.archive_typst_arguments = tk.StringVar(self,value=prefs.archive_typst_arguments)
		self.directory = tk.StringVar(self,value=prefs.build_directory)
		self.preview_root = tk.StringVar(self,value=prefs.preview_root)
		self.render_threads = tk.StringVar(self,value=str(app.renderer.workers))
		self.render_figures = tk.BooleanVar(self,value=prefs.render_figures)
		self.render_inline_commands = tk.BooleanVar(self,value=prefs.render_inline_commands)
		self.positions = {name:tk.StringVar(self,value=panel.position) for name,panel in app.dock_host.entries().items()}

	def _build_appearance_page(self) -> None:
		"""Build toolbar, zoom and general appearance controls."""
		app = self.app
		frame = self.pages['Appearance']
		fields = (
			('Tk theme', ttk.Combobox, self.theme, dict(values=app.detect_themes(), state='readonly')),
			('Toolbar display', ttk.Combobox, self.toolbar, dict(values=Preferences.MODES, state='readonly')),
			('Default document zoom (%)', ttk.Spinbox, self.zoom, dict(from_=MIN_ZOOM, to=MAX_ZOOM, increment=ZOOM_STEP, width=8)),
			('Tab width (em)', ttk.Spinbox, self.tab_width, dict(from_=MIN_TAB_WIDTH, to=MAX_TAB_WIDTH, increment=0.25, width=8)),
			('Recent files to remember (0 disables)', ttk.Spinbox, self.recent_file_limit, dict(from_=0, to=MAX_RECENT_FILE_LIMIT, increment=1, width=8)),
		)
		for row, (label, widget, variable, options) in enumerate(fields):
			ttk.Label(frame, text=label).grid(row=row, column=0, sticky='w', padx=(0,10), pady=6)
			widget(frame, textvariable=variable, **options).grid(row=row, column=1, sticky='ew' if widget is ttk.Combobox else 'w')
		ttk.Checkbutton(frame,text='Show toolbar',variable=self.toolbar_visible).grid(row=5,column=0,columnspan=2,sticky='w',pady=6)

	def _build_editing_page(self) -> None:
		"""Build selection-wrapping controls."""
		app = self.app
		prefs = app.preferences
		frame=self.pages['Editing']
		ttk.Label(frame,text='Wrap selected text when an opening character is typed. Enter one opening/closing pair per line. Clear the list to disable.',wraplength=680).grid(row=0,column=0,columnspan=2,sticky='w',pady=6)
		self.bracket_pairs=tk.Text(frame,width=20,height=10,undo=True)
		self.bracket_pairs.grid(row=1,column=0,sticky='nw')
		self.bracket_pairs.insert('1.0','\n'.join(prefs.bracket_pairs))

	def _build_fonts_page(self) -> None:
		"""Build font selectors and initialize lazy discovery state."""
		app = self.app
		prefs = app.preferences
		frame = self.pages['Fonts']
		families = sorted(available_families(app).values(), key=str.casefold)
		self.font_candidates=iter(families);self.mono_families=[];self.font_timer=None;self.font_scan_started=False
		self.font_vars = {}
		for column,label in enumerate(('Text','Family','Size (pt)','Bold','Italic')):
			ttk.Label(frame,text=label).grid(row=0,column=column,sticky='w',padx=4,pady=5)
		for row,(role,label) in enumerate((('heading','Headings'),('body','Body text'),('raw','Raw text'),('math','Math')),1):
			value = prefs.editor_fonts[role]
			variables = dict(family=tk.StringVar(self,value=value['family']),size=tk.StringVar(self,value=str(value['size'])),bold=tk.BooleanVar(self,value=value['weight']=='bold'),italic=tk.BooleanVar(self,value=value['slant']=='italic'))
			self.font_vars[role] = variables
			ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',padx=4,pady=6)
			choices = list(dict.fromkeys(['mono',str(value['family'])])) if role=='raw' else sorted(set(['New Computer Modern Math','STIX Two Math','Cambria Math','Latin Modern Math','Fira Math']+families),key=str.casefold) if role=='math' else ['sans','serif','mono']+families
			combo=ttk.Combobox(frame,textvariable=variables['family'],values=choices,state='normal' if role=='math' else 'readonly',width=25)
			combo.grid(row=row,column=1,sticky='ew',padx=4)
			if role=='raw':self.raw_font_combo=combo
			ttk.Spinbox(frame,from_=6,to=72,increment=1,textvariable=variables['size'],width=6).grid(row=row,column=2,padx=4)
			ttk.Checkbutton(frame,variable=variables['bold']).grid(row=row,column=3)
			ttk.Checkbutton(frame,variable=variables['italic']).grid(row=row,column=4)
		ttk.Label(frame,text='Defaults: sans headings, serif body text, and monospaced raw text.\nGeneric families select a suitable installed font. Sizes scale with document zoom.\nThe raw font also applies to equation and command source fields.\nMath controls rendered previews; choose an OpenType math font installed on your device.\nNew Computer Modern Math is included with Typst. Source files are unchanged.',wraplength=700,justify='left').grid(row=5,column=0,columnspan=5,sticky='w',pady=16)
		IconButton(frame,text='Restore font defaults',command=self.default_fonts).grid(row=6,column=0,columnspan=5,sticky='w',padx=4)

	def _build_colors_page(self) -> None:
		"""Build the color tree, controls and live example."""
		app = self.app
		frame = self.pages['Colors']
		frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=2);frame.columnconfigure(1,weight=3)
		left=ttk.Frame(frame);left.grid(row=0,column=0,sticky='nsew',padx=(0,8))
		left.rowconfigure(0,weight=1);left.columnconfigure(0,weight=1)
		self.color_tree = ttk.Treeview(left,columns=('hex',),show='tree headings',selectmode='browse',height=15)
		self.color_tree.heading('#0',text='Category / editor element');self.color_tree.column('#0',width=290,minwidth=160)
		self.color_tree.heading('hex',text='Color');self.color_tree.column('hex',width=90,minwidth=80,stretch=False)
		self.color_tree.grid(row=0,column=0,sticky='nsew')
		scroll=ttk.Scrollbar(left,command=self.color_tree.yview);scroll.grid(row=0,column=1,sticky='ns')
		self.color_tree.configure(yscrollcommand=scroll.set)
		self.swatches={};self.color_traces={}
		from tyx.settings.colors import COLOR_CATEGORIES
		for category,roles in COLOR_CATEGORIES.items():
			parent='category:'+category
			self.color_tree.insert('','end',iid=parent,text=category,open=True)
			for key in roles:
				self.color_tree.insert(parent,'end',iid=key,text=COLOR_ROLES[key][0],values=(self.color_vars[key].get(),))
				self.color_traces[key]=self.color_vars[key].trace_add('write',lambda *args,role=key:self.preview_colors(role))
		controls=self.color_controls=ttk.Frame(left);controls.grid(row=1,column=0,columnspan=2,sticky='ew',pady=6)
		for column in (0,1):controls.columnconfigure(column,weight=1,uniform='color_controls')
		entry_row=ttk.Frame(controls);entry_row.grid(row=0,column=0,sticky='ew',padx=(0,6));entry_row.columnconfigure(0,weight=1)
		ttk.Label(entry_row,text='Color:').grid(row=0,column=0,sticky='ew')
		self.color_entry=ttk.Entry(entry_row,width=10,textvariable=self.background);self.color_entry.grid(row=0,column=1,padx=(4,0))
		self.color_choose_button=IconButton(controls,text='Choose…',command=self.choose_color);self.color_choose_button.grid(row=0,column=1,sticky='ew')
		self.color_default_button=IconButton(controls,text='Default for element',command=self.default_color);self.color_default_button.grid(row=1,column=0,sticky='ew',padx=(0,6),pady=(5,0))
		IconButton(controls,text='Restore all defaults',command=self.default_colors).grid(row=1,column=1,sticky='ew',pady=(5,0))
		right=ttk.Frame(frame);right.grid(row=0,column=1,sticky='nsew');right.columnconfigure(0,weight=1);right.rowconfigure(1,weight=1)
		ttk.Label(right,text='Live editor example').grid(row=0,column=0,sticky='w',pady=(0,5))
		from tyx.ui.dialogs.color_example import ColorExample
		self.color_example=ColorExample(right,app,{key:variable.get() for key,variable in self.color_vars.items()})
		self.color_example.grid(row=1,column=0,sticky='nsew');self.color_preview=self.color_example.text
		self.color_tree.bind('<<TreeviewSelect>>',self.select_color)
		self.color_tree.selection_set('background')
		for key in self.color_vars:self.preview_colors(key,update_example=False)

	def _build_commands_page(self) -> None:
		"""Build the inline command list editor."""
		app = self.app
		frame = self.pages['Inline commands']
		ttk.Label(frame,text='Command names to fold and edit inline (one per line).\nUse names without #. All arguments and the content body remain editable.').pack(anchor='w')
		self.commands = tk.Text(frame,height=9,width=50,wrap='none',font='TkFixedFont')
		apply_tabs(self.commands)
		self.commands.pack(fill='both',expand=True,pady=5)
		self.commands.insert('1.0','\n'.join(app.inline_commands))

	def _build_build_page(self) -> None:
		"""Build the named build configuration editor."""
		app = self.app
		from tyx.ui.dialogs.build_profiles import BuildProfiles
		self.build_profiles=BuildProfiles(self,self.pages['Build'])

	def _build_panels_page(self) -> None:
		"""Build panel docking controls."""
		app = self.app
		frame = self.pages['Panels']
		for row,(name,title) in enumerate((('references','References'),('outline','Document outline'),('build_output','Build output'),('find_replace','Find and replace'),('archive','Archive contents'),('git','Git'),('git_history','Git History'))):
			ttk.Label(frame,text=title).grid(row=row,column=0,sticky='w',pady=7,padx=(0,12))
			ttk.Combobox(frame,textvariable=self.positions[name],values=Preferences.DOCK_POSITIONS,state='readonly').grid(row=row,column=1,sticky='ew')
		ttk.Label(frame,text='Drag a panel header onto a view to split it, onto an outer edge to dock, or outside the window to float.\nUse each panel’s ⋮ menu for docking and hiding.',wraplength=590).grid(row=row+1,column=0,columnspan=2,sticky='w',pady=12)

	def _build_spelling_page(self) -> None:
		"""Build dictionary and spell-checking controls."""
		app = self.app
		frame = self.pages['Spelling']
		app.ensure_spelling(wait=True)
		self.spell_enabled = tk.BooleanVar(value=app.spell_enabled.get())
		self.spell_language = tk.StringVar(value=app.spell_language)
		ttk.Checkbutton(frame,text='Check spelling while typing',variable=self.spell_enabled).grid(row=0,column=0,columnspan=2,sticky='w',pady=6)
		ttk.Label(frame,text='Dictionary language').grid(row=1,column=0,sticky='w',padx=(0,12))
		ttk.Combobox(frame,textvariable=self.spell_language,values=getattr(app.spell_service,'languages',()),state='readonly').grid(row=1,column=1,sticky='ew')
		ttk.Label(frame,wraplength=600,justify='left',text='Dictionaries are detected through the device’s Enchant library. Install Enchant and the desired system dictionaries if none are listed. Restart after installing dictionaries. Only prose is checked; Typst code, directives, raw text, labels, references and math are excluded. Right-click an underlined word for corrections.').grid(row=2,column=0,columnspan=2,sticky='w',pady=12)

	def _build_shortcuts_page(self) -> None:
		"""Build the searchable keyboard shortcut editor."""
		app = self.app
		frame = self.pages['Keyboard shortcuts']
		from tyx.ui.shortcuts import ACTIONS
		self.shortcut_values = app.shortcuts.values.copy()
		self.shortcut_tree = ttk.Treeview(frame,columns=('action','keys'),show='headings',selectmode='browse',height=10)
		self.shortcut_tree.heading('action',text='Action'); self.shortcut_tree.heading('keys',text='Key sequences')
		self.shortcut_tree.column('action',width=280); self.shortcut_tree.column('keys',width=260)
		search = ttk.Frame(frame)
		search.grid(row=0,column=0,columnspan=4,sticky='ew',pady=(0,6))
		search.columnconfigure(1,weight=1)
		ttk.Label(search,text='Search:').grid(row=0,column=0,padx=(0,6))
		self.shortcut_search = tk.StringVar(self)
		self.shortcut_search_entry = ttk.Entry(search,textvariable=self.shortcut_search)
		self.shortcut_search_entry.grid(row=0,column=1,sticky='ew')
		IconButton(search,text='Clear',command=lambda:self.shortcut_search.set('')).grid(row=0,column=2,padx=(6,0))
		self.shortcut_count = ttk.Label(search)
		self.shortcut_count.grid(row=1,column=0,columnspan=3,sticky='w',pady=(3,0))
		self.shortcut_tree.grid(row=1,column=0,columnspan=3,sticky='nsew'); frame.rowconfigure(1,weight=1)
		scroll = ttk.Scrollbar(frame,command=self.shortcut_tree.yview); scroll.grid(row=1,column=3,sticky='ns'); self.shortcut_tree.configure(yscrollcommand=scroll.set)
		for action,(label,context,_) in ACTIONS.items(): self.shortcut_tree.insert('', 'end',iid=action,values=(label,self.shortcut_values[action]))
		self.shortcut_entry = tk.StringVar()
		ttk.Entry(frame,textvariable=self.shortcut_entry).grid(row=2,column=0,columnspan=2,sticky='ew',pady=5)
		IconButton(frame,text='Set',command=self.set_shortcut).grid(row=2,column=2)
		self.shortcut_tree.bind('<<TreeviewSelect>>',lambda e:self.shortcut_entry.set(self.shortcut_values[self.shortcut_tree.selection()[0]]) if self.shortcut_tree.selection() else None)
		IconButton(frame,text='Restore defaults',command=self.reset_shortcuts).grid(row=3,column=0,sticky='w')
		ttk.Label(frame,text='Search action names or assigned keys. Select an action, edit its keys and click Set. Use <Control-s>, <F5> or <Shift-Tab>. Separate alternatives with semicolons. Leave empty to disable.',wraplength=600).grid(row=4,column=0,columnspan=3,sticky='w',pady=6)
		self.shortcut_search_trace = self.shortcut_search.trace_add('write',self.filter_shortcuts)
		self.filter_shortcuts()

	def page_changed(self, event: tk.Event) -> None:
		"""Handle changes to the page.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.notebook.select()==str(self.pages['Configuration Files']):self.transfer.configuration_files.refresh()
		if self.notebook.select()==str(self.pages['Fonts']) and not self.font_scan_started:
			self.font_scan_started=True
			self.font_timer=self.after(1,self.scan_fonts)

	def scan_fonts(self) -> None:
		"""Scan the fonts."""
		self.font_timer=None
		for _ in range(8):
			family=next(self.font_candidates,None)
			if family is None:
				self.raw_font_combo.configure(values=list(dict.fromkeys(['mono',self.font_vars['raw']['family'].get(),*self.mono_families])))
				return
			if monospaced(self.app,family):self.mono_families.append(family)
		self.raw_font_combo.configure(values=list(dict.fromkeys(['mono',self.font_vars['raw']['family'].get(),*self.mono_families])))
		self.font_timer=self.after(1,self.scan_fonts)

	def filter_shortcuts(self, *args: tuple[Any, ...]) -> None:
		"""Filter rows without discarding bindings or unsaved shortcut edits.

		Parameters
		----------
		*args : tuple, optional
			Additional arguments supplied by Tk variable traces; their values
			are ignored.
		"""
		from tyx.ui.shortcuts import ACTIONS
		terms = self.shortcut_search.get().casefold().split()
		selected = self.shortcut_tree.selection()
		visible = []
		for action,(label,context,_) in ACTIONS.items():
			keys = self.shortcut_values[action]
			readable = keys.replace('Control-','Ctrl+').replace('Shift-','Shift+').replace('Alt-','Alt+')
			text = ' '.join((label,context,action.replace('_',' '),keys,readable)).casefold()
			if all(term in text for term in terms):
				self.shortcut_tree.move(action,'','end')
				visible.append(action)
			else:
				self.shortcut_tree.detach(action)
		if any(action not in visible for action in selected):
			self.shortcut_tree.selection_remove(*selected)
			self.shortcut_entry.set('')
		self.shortcut_count.configure(text=f'{len(visible)} of {len(ACTIONS)} actions' if visible else 'No matching shortcuts')

	def set_shortcut(self) -> None:
		"""Set the shortcut."""
		selection=self.shortcut_tree.selection()
		if selection:
			action=selection[0]; value=self.shortcut_entry.get().strip()
			self.shortcut_values[action]=value
			self.shortcut_tree.set(action,'keys',value)
			self.filter_shortcuts()

	def reset_shortcuts(self) -> None:
		"""Reset the shortcuts."""
		from tyx.ui.shortcuts import DEFAULTS
		self.shortcut_values=DEFAULTS.copy()
		for action,value in self.shortcut_values.items(): self.shortcut_tree.set(action,'keys',value)
		self.shortcut_entry.set('')
		self.filter_shortcuts()

	def fit_interface(self) -> None:
		"""Keep tab captions and preference controls usable at the desktop font size."""
		if not hasattr(self,'notebook') or getattr(self,'_fitting_interface',False):return
		self._fitting_interface = True
		try:self._fit_interface()
		finally:self._fitting_interface=False

	def _fit_interface(self) -> None:
		"""Fit the interface."""
		self.update_idletasks()
		style=self.app.style
		face=font.Font(root=self,font=style.lookup('TNotebook.Tab','font') or 'TkDefaultFont')
		padding=self.tk.splitlist(style.lookup('TNotebook.Tab','padding') or '0')
		padding=[self.winfo_pixels(value) for value in padding]
		horizontal=2*padding[0] if len(padding)<3 else padding[0]+padding[2]
		vertical=2*(padding[1] if len(padding)>1 else padding[0]) if len(padding)<4 else padding[1]+padding[3]
		tabs=self.notebook.tabs()
		strip=sum(face.measure(self.notebook.tab(tab,'text'))+horizontal+8 for tab in tabs)+24
		available=max(320,self.winfo_screenwidth()-40)
		position='nw' if strip<=available else 'wn'
		if style.lookup('Preferences.TNotebook','tabposition')!=position:
			style.configure('Preferences.TNotebook',tabposition=position)
			self.update_idletasks()
		width=max(760,strip if position=='nw' else 760,self.notebook.winfo_reqwidth()+12)
		footer=0
		for child in self.winfo_children():
			if child is self.notebook or child.winfo_manager()!='pack':continue
			value=child.pack_info().get('pady',0)
			pad=value if isinstance(value,(tuple,list)) else self.tk.splitlist(str(value))
			vertical_pad=sum(self.winfo_pixels(value) for value in pad)*(2 if len(pad)==1 else 1)
			footer+=child.winfo_reqheight()+vertical_pad
		height=max(480,self.notebook.winfo_reqheight()+footer+12)
		if position=='wn':height=max(height,len(tabs)*(face.metrics('linespace')+vertical+8)+footer+12)
		width=min(available,width);height=min(max(360,self.winfo_screenheight()-70),height)
		self.minsize(width,height)
		if self.winfo_width()<width or self.winfo_height()<height:
			self.geometry(f'{max(width,self.winfo_width())}x{max(height,self.winfo_height())}')

	def default_fonts(self) -> None:
		"""Restore the default fonts in the pending preference controls."""
		for role,values in DEFAULT_FONTS.items():
			variables=self.font_vars[role]
			variables['family'].set(values['family']);variables['size'].set(str(values['size']))
			variables['bold'].set(values['weight']=='bold');variables['italic'].set(values['slant']=='italic')

	def select_color(self,event: tk.Event | None=None) -> None:
		"""Select the color.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		selection=self.color_tree.selection();role=selection[0] if selection and selection[0] in self.color_vars else None
		self.color_entry.configure(state='normal' if role else 'disabled')
		for button in (self.color_choose_button,self.color_default_button):button.state(['!disabled'] if role else ['disabled'])
		if role:self.color_entry.configure(textvariable=self.color_vars[role])

	def preview_colors(self,key: str, *, update_example: bool=True) -> None:
		"""Preview the colors.

		Parameters
		----------
		key : str
			Key identifying the requested item or cached result.
		update_example : bool, optional
			Whether to refresh the color preview after the change.
		"""
		value=self.color_vars[key].get()
		self.color_tree.set(key,'hex',value)
		if valid_color(value):
			image=tk.PhotoImage(master=self,width=14,height=14)
			image.put('#000000',to=(0,0,14,14))
			image.put(value,to=(1,1,13,13))
			self.swatches[key]=image
			self.color_tree.item(key,image=image)
		if not update_example or getattr(self,'batching_colors',False) or not hasattr(self,'color_preview'):return
		colors={key:variable.get() if valid_color(variable.get()) else DEFAULT_COLORS[key] for key,variable in self.color_vars.items()}
		self.color_example.update_colors(colors)

	def default_color(self) -> None:
		"""Restore the pending default for the selected editor color."""
		selection=self.color_tree.selection()
		if selection and selection[0] in self.color_vars:self.color_vars[selection[0]].set(DEFAULT_COLORS[selection[0]])

	def default_colors(self) -> None:
		"""Restore every editor color in the pending preference palette."""
		for key,value in DEFAULT_COLORS.items(): self.color_vars[key].set(value)

	def choose_color(self) -> None:
		"""Choose the color."""
		selection=self.color_tree.selection()
		if not selection or selection[0] not in self.color_vars:return
		key=selection[0]
		value=self.color_vars[key].get()
		_,color=colorchooser.askcolor(parent=self,color=value if valid_color(value) else DEFAULT_COLORS[key],title=COLOR_ROLES[key][0])
		if color:self.color_vars[key].set(color)

	def choose_directory(self, variable: tk.StringVar | None=None, title: str='Build working directory') -> None:
		"""Choose the directory.

		Parameters
		----------
		variable : tk.StringVar | None, optional
			Variable used by this operation.
		title : str, optional
			Title shown for the dialog, document or navigation item.
		"""
		from pathlib import Path
		from tyx.services.build import working_directory
		variable = self.directory if variable is None else variable
		try:path = working_directory(variable.get(),self.app.document,validate=False)
		except (OSError,ValueError,RuntimeError):path = Path(self.app.root_path)
		value = file_dialogs.askdirectory(parent=self,title=title,initialdir=path)
		if value: variable.set(value)

	def apply(self,close: bool=False) -> bool:
		"""Apply the preferences dialog.

		Parameters
		----------
		close : bool, optional
			Whether to close the dialog after successfully applying changes.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		app = self.app
		store_suspended=app.preferences.store.suspended
		old_shortcuts=app.preferences.shortcuts.copy()
		old_recent_limit=app.preferences.recent_file_limit
		spelling_changed=(self.spell_enabled.get()!=app.spell_enabled.get() or self.spell_language.get()!=app.spell_language)
		theme_changed=self.theme.get()!=app.style.theme_use()
		toolbar_changed=self.toolbar.get()!=app.toolbar_display.get()
		visibility_changed=self.toolbar_visible.get()!=app.toolbar_visible.get()
		try:
			commands = normalize_commands([line.strip() for line in self.commands.get('1.0','end').splitlines() if line.strip()])
			if commands!=app.inline_commands and any(view.draft is not None for tab in app.tabs for view in tab.views):
				raise ValueError('Apply or cancel inline component edits before changing the command list.')
			from tyx.ui.shortcuts import validate_shortcuts
			validate_shortcuts(self.shortcut_values)
			for value in self.shortcut_values.values():
				for sequence in value.split(';'):
					if sequence.strip():
						try: app.tk.call('bind','ShortcutValidation',sequence,'break')
						except tk.TclError as error: raise ValueError(str(error)) from error
						finally: app.tk.call('bind','ShortcutValidation',sequence,'')
			if self.spell_language.get() and self.spell_language.get() not in getattr(app.spell_service,'languages',()): raise ValueError('Choose a detected dictionary.')
			colors = validate_colors({key:var.get() for key,var in self.color_vars.items()})
			fonts = validate_fonts({role:dict(family=values['family'].get(),size=int(values['size'].get()),weight='bold' if values['bold'].get() else 'normal',slant='italic' if values['italic'].get() else 'roman') for role,values in self.font_vars.items()})
			if not monospaced(app,fonts['raw']['family']):raise ValueError('Choose a monospaced raw-text font.')
			preview_root_changed = self.preview_root.get() != app.preferences.preview_root
			rendering_changed = (self.render_figures.get(), self.render_inline_commands.get()) != (app.preferences.render_figures, app.preferences.render_inline_commands)
			fonts_changed = fonts != app.preferences.editor_fonts
			math_changed = fonts['math'] != app.preferences.editor_fonts['math']
			width = validate_tab_width(float(self.tab_width.get()))
			width_changed = width != app.preferences.tab_width
			zoom = int(self.zoom.get())
			render_threads = validate_render_threads(int(self.render_threads.get()))
			if theme_changed:app.appearance.prepare_theme(self.theme.get())
			previous = app.preferences.snapshot()
			app.preferences.store.suspended=False
			app.preferences.update(
				appearance=replace(previous.appearance, toolbar_display=self.toolbar.get(), editor_background=self.background.get(),
					theme=self.theme.get(), toolbar_visible=self.toolbar_visible.get(), editor_colors=colors, editor_fonts=fonts),
				editing=replace(previous.editing, inline_commands=commands, shortcuts=self.shortcut_values, tab_width=width, bracket_pairs=tuple(self.bracket_pairs.get('1.0','end-1c').splitlines())),
				build=self.build_profiles.settings(),
				workspace=replace(self.transfer.workspace or previous.workspace, default_zoom=zoom, docks={name: value.get() for name, value in self.positions.items()},
					recent_file_limit=int(self.recent_file_limit.get())),
				spelling=replace(previous.spelling, spell_enabled=self.spell_enabled.get(), spell_language=self.spell_language.get()))
		except (OSError,ValueError) as error:
			app.preferences.store.suspended=store_suspended
			self.error.configure(text=str(error)); return False
		app.renderer.configure(render_threads)
		app.builds.refresh_configurations()
		if self.shortcut_values!=old_shortcuts: app.shortcuts.configure(self.shortcut_values)
		app.spell_enabled.set(self.spell_enabled.get()); app.spell_language=self.spell_language.get()
		if spelling_changed: app.refresh_spelling()
		if self.shortcut_values!=old_shortcuts or app.preferences.recent_file_limit!=old_recent_limit: app.setup_menu()
		if theme_changed:
			app.style.theme_use(self.theme.get())
			if app.kde_theme is not None:app.kde_theme.refresh()
		app.toolbar_display.set(self.toolbar.get())
		if toolbar_changed or theme_changed: app.configure_toolbar(persist=False)
		app.toolbar_visible.set(self.toolbar_visible.get())
		if visibility_changed: app.toggle_toolbar(persist=False)
		# Custom ttk editor styles belong to each theme, even with the same palette.
		if colors!=app.editor_colors or theme_changed: app.apply_editor_colors(colors)
		if fonts_changed: app.apply_editor_fonts()
		if math_changed: app.refresh_equation_previews()
		if preview_root_changed or rendering_changed: app.refresh_figure_previews()
		if width_changed: app.apply_editor_indentation()
		if commands!=app.inline_commands:
			app.inline_commands = commands
			for tab in app.tabs: app.document_changed(tab,tab.editor.source_offset('insert'))
		layout_changed=self.transfer.workspace is not None
		for name,panel in app.dock_host.entries().items():
			if self.transfer.workspace is None and panel.position!=self.positions[name].get():
				app.dock_host.set_position(name,self.positions[name].get(),persist=False);layout_changed=True
		self.transfer.activate_workspace()
		if layout_changed:app.save_docks()
		if self.notebook.select()==str(self.pages['Configuration Files']):self.transfer.configuration_files.refresh()
		self.error.configure(text='')
		app.status.set('Preferences saved.')
		if close: self.destroy()
		return True

	def destroy(self) -> None:
		"""Destroy the preferences dialog and release its resources."""
		if getattr(self,'font_timer',None) is not None:self.after_cancel(self.font_timer);self.font_timer=None
		if getattr(self, 'shortcut_search_trace', None):
			self.shortcut_search.trace_remove('write', self.shortcut_search_trace)
			self.shortcut_search_trace = None
		for key, trace in getattr(self, 'color_traces', {}).items():
			self.color_vars[key].trace_remove('write', trace)
		self.color_traces = {}
		getattr(self, 'swatches', {}).clear()
		super().destroy()
