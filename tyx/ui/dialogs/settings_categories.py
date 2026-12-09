"""Choose configuration categories before exporting or staging an import."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from collections.abc import Iterable
from tyx.settings.configuration_files import configuration_files
from pathlib import Path
from tyx.ui.dialogs.prompts import ModalDialog
from tyx.ui.icons import IconButton


class SettingsCategories(ModalDialog):
	def __init__(self, parent: tk.Misc, categories: Iterable[str], *, importing: bool=False) -> None:
		"""Initialize the settings categories.

		Parameters
		----------
		parent : tk.Misc
			Parent widget or controller that owns the created resource.
		categories : Iterable[str]
			Categories selected for export, import or display.
		importing : bool, optional
			Whether the dialog is selecting categories for an import.
		"""
		super().__init__(parent,'Import settings categories' if importing else 'Export settings categories')
		self.result: tuple[str,...] | None=None
		self.variables={name:tk.BooleanVar(self,value=True) for name in categories}
		self.all_selected=tk.BooleanVar(self,value=True)
		text='Select the categories to load. Changes remain pending until Apply or OK in Preferences.' if importing else 'Select the saved settings to export. Next, choose the ZIP archive destination.'
		ttk.Label(self.content,text=text,wraplength=540,justify='left').grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,8))
		self.select_all=ttk.Checkbutton(self.content,text='Select all',variable=self.all_selected,command=self.toggle_all)
		self.select_all.grid(row=1,column=0,columnspan=2,sticky='w',pady=(0,8))
		filenames={item.category:item.path.name for item in configuration_files(Path('preferences.json'))}
		self.checks={}
		for row,(name,variable) in enumerate(self.variables.items(),2):
			button=ttk.Checkbutton(self.content,text=name,variable=variable,command=self.changed)
			button.grid(row=row,column=0,sticky='w',padx=(12,16),pady=3);self.checks[name]=button
			ttk.Label(self.content,text=filenames[name]).grid(row=row,column=1,sticky='w',pady=3)
		self.confirm=IconButton(self.actions,text='Import' if importing else 'Continue…',icon_action='open' if importing else 'save',command=self.accept)
		self.confirm.pack(side='left')
		self.cancel_button=IconButton(self.actions,text='Cancel',command=self.cancel);self.cancel_button.pack(side='right')
		self.initial_focus=self.confirm

	def toggle_all(self) -> None:
		"""Select or clear every settings-category checkbox."""
		for variable in self.variables.values():variable.set(self.all_selected.get())
		self.changed()

	def changed(self) -> None:
		"""Update Select all and confirmation state from the category checks."""
		selected=[variable.get() for variable in self.variables.values()]
		self.all_selected.set(all(selected))
		self.confirm.state(['!disabled'] if any(selected) else ['disabled'])

	def accept(self) -> None:
		"""Confirm the current settings categories selection."""
		if self.focus_get() is self.cancel_button:self.cancel();return
		selected=tuple(name for name,variable in self.variables.items() if variable.get())
		if selected:self.result=selected;self.finish()

	def destroy(self) -> None:
		"""Destroy the settings categories and release its resources."""
		super().destroy();self.variables.clear();self.all_selected=None


def choose_categories(parent: tk.Misc, categories: Iterable[str], *, importing: bool=False) -> tuple[str,...] | None:
	"""Choose the categories.

	Parameters
	----------
	parent : tk.Misc
		Parent widget or controller that owns the created resource.
	categories : Iterable[str]
		Categories selected for export, import or display.
	importing : bool, optional
		Whether the dialog is selecting categories for an import.

	Returns
	-------
	tuple[str, ...] | None
		Collected values in the order and structure defined by this
		operation.
	"""
	dialog=SettingsCategories(parent,categories,importing=importing);dialog.show();return dialog.result
