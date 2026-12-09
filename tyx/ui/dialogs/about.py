"""Themed application identity and a short development history."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.app


from tkinter import ttk

from tyx import __version__
from tyx.ui.icons import IconButton
from tyx.ui.dialogs.prompts import ModalDialog


HISTORY = (
	'TyX began in November 2026 as a LyX-inspired editor for ordinary Typst files. '
	'Iterative development added native equation previews, recursive figure and '
	'command editors, references, split views and desktop integration. '
	'Version 0.21 introduced the TyX name and its own visual identity.'
)


class AboutDialog(ModalDialog):
	"""Show the application logo without loading another copy of its image.

	Parameters
	----------
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	"""

	def __init__(self, app: tyx.ui.app.Application) -> None:
		"""Initialize the about dialog.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		super().__init__(app, 'About TyX')
		self.resizable(False, False)
		self.logo = app.application_icons[-1]
		identity = ttk.Frame(self.content)
		identity.pack(fill='x')
		self.logo_label = ttk.Label(identity, image=self.logo)
		self.logo_label.pack(side='left', padx=(0, 16))
		words = ttk.Frame(identity)
		words.pack(side='left', fill='both', expand=True)
		ttk.Label(words, text=f'TyX {__version__}', font=('serif', 22, 'bold')).pack(anchor='w')
		ttk.Label(words, text='A writing workspace for ordinary .typ documents',
			wraplength=340, justify='left').pack(anchor='w', pady=(6, 4))
		ttk.Label(words, text='Python · Tkinter · native Typst library',
			wraplength=340, justify='left').pack(anchor='w')
		ttk.Separator(self.content).pack(fill='x', pady=12)
		ttk.Label(self.content, text='Development', font='TkHeadingFont').pack(anchor='w')
		self.history_label = ttk.Label(self.content, text=HISTORY, wraplength=490, justify='left')
		self.history_label.pack(fill='x', pady=(4, 0))
		self.initial_focus = IconButton(self.actions, text='Close', command=self.cancel)
		self.initial_focus.pack(side='right')

	def accept(self) -> None:
		"""Confirm the current about dialog selection."""
		self.cancel()
