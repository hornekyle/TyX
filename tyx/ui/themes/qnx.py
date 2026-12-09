"""Original ttk artwork inspired by classic QNX Photon controls.

Reference: QNX Neutrino User's Guide, Using the Photon microGUI:
https://developers.qnx.com/developers/docs/6.4.0/neutrino/user_guide/using_photon.html
No QNX artwork or runtime is bundled.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
from tyx.ui.themes.classic import ClassicPalette, register_classic_theme

if TYPE_CHECKING:
	from tkinter import ttk

THEME_NAME='QNX'
PALETTE=ClassicPalette(THEME_NAME,'#d5d5d5','#f4f4f4','#fbfbfb','#bcbcbc','#777777','#446faf','#9c9fab',selection_ink='#111111',ink='#111111',radius=0,photon=True)


def register_qnx_theme(style: ttk.Style) -> str:
	"""Register QNX without changing the active theme.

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
