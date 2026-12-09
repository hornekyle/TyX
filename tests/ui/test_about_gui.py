"""About identity, dialog dismissal and the splash logo's clean surroundings."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


import tkinter as tk

from tests.ui.test_gui import app, pytestmark
from tyx.ui.dialogs.about import AboutDialog, HISTORY
from tyx.ui.splash.window import SplashScreen


def test_about_shares_logo_and_shows_brief_history(app: Application) -> None:
	"""Verify about shares logo and shows brief history.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog = AboutDialog(app)
	assert dialog.title() == 'About TyX'
	assert dialog.logo is app.application_icons[-1]
	assert dialog.tk.splitlist(dialog.logo_label.cget('image')) == (str(dialog.logo),)
	assert dialog.history_label.cget('text') == HISTORY
	assert 'November 2026' in HISTORY and 'LyX' in HISTORY
	assert len(HISTORY.split()) < 80
	assert dialog.initial_focus.cget('image')
	dialog.deiconify(); app.update()
	dialog.accept()
	assert not dialog.winfo_exists()
	# Sharing the application image must not destroy it when the dialog closes.
	assert app.application_icons[-1].width() == 128


def test_help_about_opens_modal_and_closes_normally(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify help about opens modal and closes normally.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify(); app.update()
	def close_when_open(dialog: Any) -> Any:
		"""Close the when open.

		Parameters
		----------
		dialog : object
			Test case dialog supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		assert dialog.logo is app.application_icons[-1]
		dialog.after(20, dialog.cancel)
		return original(dialog)
	original = AboutDialog.show
	monkeypatch.setattr(AboutDialog, 'show', close_when_open)
	app.show_about()
	assert app.grab_current() is None
	assert app.editor.winfo_exists()


def test_splash_has_no_extra_frame_behind_logo(app: Application) -> None:
	"""Verify splash has no extra frame behind logo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	window = tk.Toplevel(app); window.withdraw()
	screen = SplashScreen(window)
	try:
		assert screen.logo is not None
		# The original frame was exposed on its bottom/right by Tk's stroke width.
		frame = [36*screen.scale, 63*screen.scale, 164*screen.scale, 191*screen.scale]
		assert not any(screen.canvas.type(item) == 'rectangle' and
			screen.canvas.coords(item) == frame for item in screen.canvas.find_all())
	finally:
		screen.close()
