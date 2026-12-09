"""Provide compact LyX-inspired controls without external theme assets.

Compact, classic writing controls inspired by LyX; no external theme
assets.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tkinter import ttk


THEME_NAME = 'TyX'


def register_tyx_theme(style: ttk.Style) -> None:
	"""Register once per interpreter without changing the selected theme.

	Parameters
	----------
	style : tkinter.ttk.Style
		Style associated with the application's Tcl interpreter.
	"""
	if THEME_NAME in style.theme_names():return
	panel, ink, edge, accent = '#e6e4df', '#252525', '#a5a39e', '#55779c'
	style.theme_create(THEME_NAME, parent='clam', settings={
		'.': {'configure': dict(background=panel, foreground=ink, bordercolor=edge,
		lightcolor='#f8f7f4', darkcolor='#aaa8a3', troughcolor='#d4d2cd',
		selectbackground=accent, selectforeground='white'),
		'map': {'foreground': [('disabled', '#888680')]}},
		'TButton': {'configure': dict(padding=(5, 2), relief='raised', anchor='center'),
		'map': {'background': [('pressed', '#cdcac3'), ('active', '#f4f2ec')]}},
		'TCheckbutton': {'configure': {'padding': (3, 2)}},
		'TRadiobutton': {'configure': {'padding': (3, 2)}},
		'TEntry': {'configure': dict(fieldbackground='white', padding=3)},
		'TCombobox': {'configure': dict(fieldbackground='white', padding=3),
		'map': {'fieldbackground': [('readonly', 'white')],
		'foreground': [('readonly', ink)], 'selectbackground': [('!disabled', accent)]}},
		'TNotebook': {'configure': dict(background=panel, tabmargins=(2, 2, 2, 0))},
		'TNotebook.Tab': {'configure': dict(padding=(9, 4), background='#d6d3cc'),
		'map': {'background': [('selected', '#faf9f5'), ('active', '#eeece6')]}},
		'TLabelframe': {'configure': dict(bordercolor=edge, relief='groove', borderwidth=1)},
		'Treeview': {'configure': dict(background='white', fieldbackground='white'),
		'map': {'background': [('selected', accent)], 'foreground': [('selected', 'white')]}},
		'Treeview.Heading': {'configure': dict(background=panel, padding=(4, 3))},
		'TProgressbar': {'configure': dict(background=accent, bordercolor=edge)},
	})
