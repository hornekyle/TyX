"""Original ttk artwork inspired by the classic KDE Plastik widget style.

Soft gray beveled controls, blue focus/selection accents and capped tabs.
No upstream artwork or Qt code is bundled.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
from tyx.ui.themes.classic import ClassicPalette, register_classic_theme

if TYPE_CHECKING:
	from tkinter import ttk

THEME_NAME='Plastik'
PALETTE=ClassicPalette(THEME_NAME,'#efefef','#ffffff','#fafafa','#d7d7d7','#7e7e7e','#5d8fce','#678db2')


def register_plastik_theme(style: ttk.Style) -> str:
	"""Register Plastik without changing the active theme.

	Parameters
	----------
	style : tkinter.ttk.Style
		Style registry in the owning application interpreter.

	Returns
	-------
	str
		Registered theme name.
	"""
	return register_classic_theme(style,PALETTE)
