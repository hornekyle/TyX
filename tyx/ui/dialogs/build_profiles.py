"""Named build-configuration editing inside the Preferences Build page."""
from __future__ import annotations
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import replace
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from tyx.settings.build_configurations import BUILD_DEFAULTS, validate_configuration, validate_configurations
from tyx.settings.rendering import MAX_RENDER_THREADS
from tyx.settings.archive_arguments import archive_arguments
from tyx.ui.dialogs.prompts import simpledialog
from tyx.ui.icons import IconButton
from tyx.ui.menu_icons import menu_icon

if TYPE_CHECKING:
	from tyx.ui.dialogs.preferences import PreferencesDialog
	from tyx.settings.schema import BuildSettings


METHODS={'Shell command':'shell','python-typst (PDF tab)':'typst'}


class BuildProfiles:
	"""Stage profile edits locally until the entire preferences dialog applies.

	Parameters
	----------
	dialog : PreferencesDialog
		Preferences owner and shared form variables.
	frame : tkinter.ttk.Frame
		Build-page container.
	"""
	def __init__(self, dialog: PreferencesDialog, frame: ttk.Frame) -> None:
		"""Initialize the build profiles.

		Parameters
		----------
		dialog : PreferencesDialog
			Dialog used by this operation.
		frame : ttk.Frame
			Container widget for the controls or rendered content.
		"""
		self.dialog=dialog;self.profiles=deepcopy(dialog.app.preferences.build_configurations)
		self.current=dialog.app.preferences.active_build_configuration
		self.method=tk.StringVar(dialog,value=next(label for label,value in METHODS.items() if value==dialog.app.preferences.build_method))
		top=ttk.Frame(frame);top.grid(row=0,column=0,columnspan=3,sticky='ew',pady=(0,8));top.columnconfigure(0,weight=1)
		self.tree=ttk.Treeview(top,show='tree',selectmode='browse',height=4)
		self.tree.grid(row=0,column=0,sticky='nsew');scroll=ttk.Scrollbar(top,command=self.tree.yview);scroll.grid(row=0,column=1,sticky='ns');self.tree.configure(yscrollcommand=scroll.set)
		buttons=ttk.Frame(top);buttons.grid(row=0,column=2,sticky='ns',padx=(6,0))
		for label,command in (('New…',self.new),('Duplicate…',self.duplicate),('Rename…',self.rename),('Delete',self.delete)):
			IconButton(buttons,text=label,image=menu_icon(dialog,'Copy' if label=='Duplicate…' else label),command=command).pack(fill='x')
		self.tree.bind('<<TreeviewSelect>>',self.select)
		ttk.Label(frame,text='Build using').grid(row=1,column=0,sticky='w')
		self.method_box=ttk.Combobox(frame,textvariable=self.method,values=tuple(METHODS),state='readonly');self.method_box.grid(row=1,column=1,columnspan=2,sticky='ew')
		ttk.Label(frame,text='Shell command').grid(row=2,column=0,sticky='w',pady=(5,0))
		ttk.Entry(frame,textvariable=dialog.command).grid(row=3,column=0,columnspan=3,sticky='ew',pady=3)
		ttk.Label(frame,text='Working directory (shell builds)').grid(row=4,column=0,sticky='w')
		ttk.Entry(frame,textvariable=dialog.directory).grid(row=5,column=0,columnspan=2,sticky='ew',pady=3)
		IconButton(frame,text='Browse…',command=dialog.choose_directory).grid(row=5,column=2,padx=(4,0))
		ttk.Label(frame,text='Root directory (native builds and previews)').grid(row=6,column=0,columnspan=3,sticky='w')
		ttk.Entry(frame,textvariable=dialog.preview_root).grid(row=7,column=0,columnspan=2,sticky='ew',pady=3)
		IconButton(frame,text='Browse…',command=lambda:dialog.choose_directory(dialog.preview_root,'Root directory')).grid(row=7,column=2,padx=(4,0))
		ttk.Label(frame,text='Archive Typst CLI arguments (optional)').grid(row=8,column=0,columnspan=3,sticky='w',pady=(5,0))
		ttk.Entry(frame,textvariable=dialog.archive_typst_arguments).grid(row=9,column=0,columnspan=3,sticky='ew',pady=3)
		ttk.Checkbutton(frame,text='Render figure and table bodies',variable=dialog.render_figures).grid(row=10,column=0,columnspan=3,sticky='w')
		ttk.Checkbutton(frame,text='Render inline-command bodies',variable=dialog.render_inline_commands).grid(row=11,column=0,columnspan=3,sticky='w')
		ttk.Label(frame,text='Render threads').grid(row=12,column=0,sticky='w',pady=(5,0))
		dialog.render_threads_spinbox=ttk.Spinbox(frame,from_=1,to=MAX_RENDER_THREADS,increment=1,textvariable=dialog.render_threads,width=6)
		dialog.render_threads_spinbox.grid(row=12,column=1,sticky='w')
		ttk.Label(frame,wraplength=750,justify='left',text='Shell placeholders: {file}, {name}, {stem}, {directory}; quoting is automatic. Relative directories use the source folder. Archive builds use the manifest entrypoint and root.\nArchive CLI arguments: e.g. --input edition=draft --pages 1-3. Blank uses python-typst; nonblank uses the installed typst executable. Quote values containing spaces.\nOpen changes are saved before building; the temporary PDF opens in a tab. Profile selection also applies its preview options.').grid(row=13,column=0,columnspan=3,sticky='w',pady=(8,0))
		self.rebuild()

	def capture(self) -> dict[str,object]:
		"""Validate the visible profile form.

		Returns
		-------
		dict of str to object
			Complete profile values.
		"""
		dialog=self.dialog
		try:threads=int(dialog.render_threads.get())
		except ValueError:raise ValueError('Render threads must be a whole number.') from None
		archive_arguments(dialog.archive_typst_arguments.get())
		return validate_configuration(dict(build_command=dialog.command.get(),build_directory=dialog.directory.get(),preview_root=dialog.preview_root.get(),render_figures=dialog.render_figures.get(),render_inline_commands=dialog.render_inline_commands.get(),render_threads=threads,build_method=METHODS.get(self.method.get(),''),archive_typst_arguments=dialog.archive_typst_arguments.get()))

	def store(self) -> bool:
		"""Retain current edits before selecting or copying another profile.

		Returns
		-------
		bool
			Whether form validation succeeded.
		"""
		try:
			values=self.capture()
			if self.current:self.profiles[self.current]=values
			return True
		except ValueError as error:self.dialog.error.configure(text=str(error));return False

	def rebuild(self) -> None:
		"""Refresh the profile list without losing the current form draft."""
		self.tree.delete(*self.tree.get_children())
		for name in self.profiles:self.tree.insert('','end',iid=name,text=name)
		if self.current in self.profiles:self.tree.selection_set(self.current);self.tree.see(self.current)

	def load(self, name: str, *, fallback: Mapping[str,object] | None=None) -> None:
		"""Display one profile's settings in the shared form variables.

		Parameters
		----------
		name : str
			Profile to display.
		fallback : mapping of str to object, optional
			Imported flat settings when there is no named configuration.
		"""
		self.current=name;values=self.profiles.get(name,fallback if fallback is not None else BUILD_DEFAULTS);dialog=self.dialog
		for key,variable in (('build_command',dialog.command),('archive_typst_arguments',dialog.archive_typst_arguments),('build_directory',dialog.directory),('preview_root',dialog.preview_root),('render_figures',dialog.render_figures),('render_inline_commands',dialog.render_inline_commands),('render_threads',dialog.render_threads)):variable.set(values[key])
		self.method.set(next(label for label,value in METHODS.items() if value==values['build_method']))

	def select(self, event: tk.Event | None=None) -> None:
		"""Save one form draft before displaying another profile.

		Parameters
		----------
		event : tkinter.Event, optional
			Profile-list selection notification.
		"""
		selected=self.tree.selection()
		if not selected or selected[0]==self.current:return
		if not self.store():self.tree.selection_set(self.current);return
		self.load(selected[0]);self.dialog.error.configure(text='')

	def ask_name(self, title: str, initial: str='') -> str | None:
		"""Ask for a unique visible profile name.

		Parameters
		----------
		title : str
			Dialog heading.
		initial : str, optional
			Suggested name.

		Returns
		-------
		str or None
			Validated name, or no change after cancel or an invalid name.
		"""
		name=simpledialog.askstring(title,'Configuration name:',initialvalue=initial,parent=self.dialog)
		if name is None:return None
		name=name.strip()
		try:
			validate_configurations({name:BUILD_DEFAULTS})
			if any(value.casefold()==name.casefold() and value!=initial for value in self.profiles) or name in self.profiles and name!=initial:raise ValueError('Choose a unique configuration name.')
		except ValueError as error:self.dialog.error.configure(text=str(error));return None
		return name

	def new(self) -> None:
		"""Create an empty shell-build configuration with ordinary defaults."""
		if not self.store():return
		name=self.ask_name('New build configuration')
		if name is not None:self.profiles[name]=dict(BUILD_DEFAULTS);self.load(name);self.rebuild()

	def duplicate(self) -> None:
		"""Copy all current build settings into a separately named profile."""
		if not self.store():return
		name=self.ask_name('Duplicate build configuration')
		if name is not None:self.profiles[name]=self.capture();self.load(name);self.rebuild()

	def rename(self) -> None:
		"""Rename the selected configuration while preserving its settings."""
		if not self.current or not self.store():return
		name=self.ask_name('Rename build configuration',self.current)
		if name is not None:
			self.profiles={name if key==self.current else key:value for key,value in self.profiles.items()};self.current=name;self.rebuild()

	def delete(self) -> None:
		"""Remove a named profile, leaving default build options when none remain."""
		if not self.current:return
		self.profiles.pop(self.current);self.load(next(iter(self.profiles),''));self.rebuild()

	def settings(self) -> BuildSettings:
		"""Return a complete build-settings snapshot for atomic preferences apply.

		Returns
		-------
		BuildSettings
			All profiles, the selected name and its active compatibility values.
		"""
		values=self.capture()
		if self.current:self.profiles[self.current]=values
		validate_configurations(self.profiles)
		return replace(self.dialog.app.preferences.snapshot().build,**values,build_configurations=deepcopy(self.profiles),active_build_configuration=self.current)
