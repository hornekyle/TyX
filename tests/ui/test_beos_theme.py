"""Embedded theme registration, persistence and functional themed controls."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import gc
import os
import tkinter as tk
from tkinter import ttk

import pytest
from tests.ui.test_gui import app, set_document
from tyx.ui.themes.beos import register_beos_theme, THEME_NAME, BLUE
from tyx.settings.preferences import Preferences

pytestmark = pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def test_embedded_theme_registers_without_selecting_or_removing_other_themes(app: Application) -> None:
	"""Verify embedded theme registers without selecting or removing other themes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	before=app.style.theme_use()
	available=set(app.detect_themes())
	assert THEME_NAME in available and {'clam','alt','default','classic'}<=available
	count=len(app.beos_theme_images)
	assert count>40
	assert register_beos_theme(app.style)==THEME_NAME
	assert len(app.beos_theme_images)==count and app.style.theme_use()==before


def test_preferences_select_beos_and_can_switch_back(app: Application) -> None:
	"""Verify preferences select beos and can switch back.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	original=app.style.theme_use()
	background=app.editor.cget('background')
	dialog=app.show_preferences('Appearance')
	dialog.theme.set(THEME_NAME)
	assert dialog.apply(True)
	assert app.style.theme_use()==THEME_NAME
	assert Preferences().theme==THEME_NAME
	assert app.editor.cget('background')==background
	assert app.style.lookup('Treeview','background',('selected',))==BLUE
	gc.collect()
	assert all(app.tk.call('image','type',str(image))=='photo' for image in app.beos_theme_images.values())
	app.style.theme_use(original)
	assert app.style.theme_use()==original


def test_beos_scroll_arrows_spinbox_and_checkbutton_still_work(app: Application) -> None:
	"""Verify beos scroll arrows spinbox and checkbutton still work.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.style.theme_use(THEME_NAME)
	app.deiconify()
	window=tk.Toplevel(app)
	window.geometry('500x400')
	selected=tk.BooleanVar(window,value=False)
	check=ttk.Checkbutton(window,text='Check',variable=selected);check.pack()
	check.invoke();assert selected.get()
	check.state(['disabled']);assert check.instate(['disabled'])
	spin=ttk.Spinbox(window,from_=30,to=400,increment=10)
	spin.set('100');spin.pack()
	text=tk.Text(window,height=8)
	bar=ttk.Scrollbar(window,command=text.yview)
	text.configure(yscrollcommand=bar.set)
	bar.pack(side='right',fill='y');text.pack(fill='both',expand=True)
	text.insert('1.0','\n'.join(f'Line {n}' for n in range(200)))
	app.update()
	assert spin.identify(spin.winfo_width()-8,6).endswith('uparrow')
	spin.event_generate('<Button-1>',x=spin.winfo_width()-8,y=6)
	spin.event_generate('<ButtonRelease-1>',x=spin.winfo_width()-8,y=6)
	app.update()
	assert spin.get()=='110'
	x,y=bar.winfo_width()//2,bar.winfo_height()-8
	assert bar.identify(x,y).endswith('downarrow')
	before=text.yview()
	bar.event_generate('<Button-1>',x=x,y=y)
	bar.event_generate('<ButtonRelease-1>',x=x,y=y)
	app.update()
	assert text.yview()!=before
	# Track and slider hit areas retain ttk's standard drag behavior.
	scale=ttk.Scale(window,from_=0,to=100,length=220)
	scale.pack();app.update()
	scale.set(0)
	y=scale.winfo_height()//2
	x=next(x for x in range(scale.winfo_width()) if scale.identify(x,y).endswith('slider'))
	scale.event_generate('<Button-1>',x=x,y=y)
	scale.event_generate('<B1-Motion>',x=scale.winfo_width()-12,y=y)
	scale.event_generate('<ButtonRelease-1>',x=scale.winfo_width()-12,y=y)
	assert scale.get()>80
	window.destroy()


def test_tall_combobox_keeps_one_centered_arrow_and_opens_from_button(app: Application) -> None:
	"""Verify tall combobox keeps one centered arrow and opens from button.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.style.theme_use(THEME_NAME)
	app.deiconify()
	window=tk.Toplevel(app)
	window.geometry('420x180')
	combo=ttk.Combobox(window,values=('First','Second'),state='readonly')
	combo.place(x=20,y=20,width=360,height=110)
	combo.current(0);app.update()
	x=combo.winfo_width()-12
	rows=[y for y in range(combo.winfo_height()) if combo.identify(x,y)=='BeOS.combo.downarrow']
	assert len(rows)==17
	assert rows==list(range(rows[0],rows[0]+17))
	assert abs((rows[0]+rows[-1])/2-combo.winfo_height()/2)<=1
	# Clicking the stretched background must post the same dropdown as the glyph.
	combo.event_generate('<Button-1>',x=x,y=7)
	combo.event_generate('<ButtonRelease-1>',x=x,y=7)
	app.update()
	popdown=app.tk.call('ttk::combobox::PopdownWindow',combo._w)
	assert app.tk.call('winfo','ismapped',popdown)
	app.tk.call('ttk::combobox::Unpost',combo._w)
	combo.state(['disabled']);app.update()
	assert len([y for y in range(combo.winfo_height()) if combo.identify(x,y)=='BeOS.combo.downarrow'])==17
	window.destroy()
