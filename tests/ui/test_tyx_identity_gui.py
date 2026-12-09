"""Verify branding and explicit theme preferences survive startup.

TyX branding, default appearance and explicit theme selection survive
startup.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tkinter import font, ttk

from tests.ui.test_gui import app, pytestmark
from tyx.settings.preferences import Preferences
from tyx.ui.themes.tyx import register_tyx_theme


def test_default_identity_theme_and_icons(app: Application) -> None:
	"""Verify default identity theme and icons.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	assert app.title() == 'Untitled.typ — TyX'
	# Tk normalizes the capitalization of its internal class name.
	assert app.winfo_class().casefold() == 'tyx'
	assert app.style.theme_use() == 'TyX'
	assert app.style.lookup('TEntry', 'fieldbackground') == 'white'
	assert app.editor.cget('background') == app.preferences.editor_background
	assert [icon.width() for icon in app.application_icons] == [16, 32, 128]
	before = app.style.theme_names()
	register_tyx_theme(app.style)
	assert app.style.theme_names() == before
	app.style.theme_use('clam')
	register_tyx_theme(app.style)
	assert app.style.theme_use() == 'clam'


def test_theme_can_be_selected_persistently_and_large_controls_fit(app: Application) -> None:
	"""Verify theme can be selected persistently and large controls fit.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	dialog = app.show_preferences('Appearance')
	dialog.theme.set('TyX')
	assert dialog.apply(True)
	assert Preferences().theme == 'TyX'
	large = font.Font(root=app, family='sans', size=28)
	app.style.configure('Large.TButton', font=large)
	app.style.configure('Large.TNotebook.Tab', font=large)
	button = ttk.Button(app, text='Open document', style='Large.TButton')
	button.pack()
	book = ttk.Notebook(app, style='Large.TNotebook')
	book.pack()
	book.add(ttk.Frame(book), text='A tall tab\nSecond line')
	app.update()
	assert button.winfo_reqheight() > large.metrics('linespace')
	assert button.winfo_reqwidth() >= large.measure('Open document')
	assert book.winfo_reqheight() >= 2 * large.metrics('linespace')
	button.destroy(); book.destroy()
