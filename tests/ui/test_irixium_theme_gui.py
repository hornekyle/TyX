"""Verify Irixium registration, drawing, sizing and integration.

Bundled Irixium registration, drawing states, sizing and application
integration.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import tkinter as tk
from tkinter import ttk,font
from tests.ui.test_gui import app,pytestmark
from tyx.ui.themes.irixium import register_irixium_theme, FIELD, PANEL, tab, indicator
from tyx.settings.preferences import Preferences


def test_irixium_registration_states_and_persistence(app: Application) -> None:
	"""Verify irixium registration states and persistence.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	before=app.style.theme_use();images=app.irixium_theme_images
	assert register_irixium_theme(app.style)=='Irixium' and app.style.theme_use()==before
	assert images is app.irixium_theme_images and 'Irixium' in app.detect_themes()
	app.style.theme_use('Irixium');app.deiconify();app.update()
	assert app.style.lookup('TFrame','background')==PANEL
	assert app.style.lookup('TEntry','fieldbackground')==FIELD
	assert 'Irixium.button' in str(app.style.layout('TButton'))
	assert 'Irixium.combo.downarrow' in str(app.style.layout('TCombobox'))
	app.preferences.save(theme='Irixium');assert Preferences(app.preferences.path).theme=='Irixium'
	assert indicator(selected=True).getpixel((7,12))[:3]==(214,0,0)
	assert tab().getpixel((0,0))[3]==0 and tab(selected=True).getpixel((15,10))[:3]==(193,193,193)


def test_irixium_controls_fit_larger_font_and_theme_switching_preserves_source(app: Application) -> None:
	"""Verify irixium controls fit larger font and theme switching retains source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.style.theme_use('Irixium')
	large=font.Font(root=app,family='sans',size=20)
	app.style.configure('Large.TButton',font=large)
	frame=ttk.Frame(app);frame.pack()
	button=ttk.Button(frame,text='Keep editor version',style='Large.TButton');button.pack()
	combo=ttk.Combobox(frame,values=['One','Two'],font=large,state='readonly');combo.pack()
	check=ttk.Checkbutton(frame,text='Selected');check.pack();check.state(['selected'])
	app.update()
	assert button.winfo_width()>=large.measure('Keep editor version')+12
	assert button.winfo_height()>=large.metrics('linespace')+6
	assert combo.winfo_height()>=large.metrics('linespace')+4
	combo.state(['disabled']);app.update();combo.state(['!disabled'])
	source=app.document.text
	for theme in ('BeOS','clam','Irixium'):app.style.theme_use(theme);app.update()
	assert app.document.text==source
	frame.destroy()
