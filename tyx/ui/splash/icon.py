"""Original TyX wordmark icons for application and child windows."""
from __future__ import annotations


import base64
from importlib.resources import files
import tkinter as tk


def set_window_icon(window: tk.Misc) -> None:
	"""Set Tk's default icon for the application and its child windows.

	Parameters
	----------
	window : tkinter.Misc
		Tk window whose native identity or activation is inspected.
	"""
	assets = files("tyx").joinpath("assets")
	window.application_icons = [
		tk.PhotoImage(master=window, data=base64.b64encode(assets.joinpath(name).read_bytes()))
		for name in ("tyx-16.png", "tyx-32.png", "tyx-128.png")
	]
	window.iconphoto(True, *window.application_icons)
