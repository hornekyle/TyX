"""Retained menu surfaces, theme sizing, input and popup ownership."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from types import SimpleNamespace
import tkinter as tk
from tkinter import font,ttk
from tests.ui.test_gui import app,pytestmark
from tyx.ui.menus import Menu, appearance


def key(controller: Any,name: str,char: str='') -> None:
	"""Return the key for the menus GUI.

	Parameters
	----------
	controller : object
		Test case controller supplied to this regression check.
	name : str
		Name of the requested item, field or resource.
	char : str, optional
		Source character to classify or translate.
	"""
	controller.key(SimpleNamespace(keysym=name,char=char))


def test_switching_bar_reuses_mapped_surface_and_hover_retains_canvas(app: Application) -> None:
	"""Verify switching bar reuses mapped surface and hover retains canvas.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();bar=app.menu_widget
	bar.open(0);app.update();controller=bar.controller;surface=controller.windows[0]
	mapped=[];unmapped=[]
	surface.bind('<Map>',lambda e:mapped.append(e.widget),add=True)
	surface.bind('<Unmap>',lambda e:unmapped.append(e.widget),add=True)
	for i in (1,2,0,1):
		first,last,*_=bar.ranges[i]
		controller.motion(SimpleNamespace(x_root=bar.canvas.winfo_rootx()+int((first+last)/2),y_root=bar.canvas.winfo_rooty()+5))
		app.update()
		assert controller.windows[0] is surface and surface.visible
	assert not mapped and not unmapped
	items=surface.canvas.find_all();paints=surface.render_count
	row=surface.rows[0];event=SimpleNamespace(x_root=surface.winfo_rootx()+40,y_root=surface.winfo_rooty()+row['top']+5)
	for _ in range(30):controller.motion(event)
	app.update()
	assert surface.render_count==paints and surface.canvas.find_all()==items
	assert surface.active==0
	controller.close()


def test_navigation_submenus_checks_radio_and_keepopen(app: Application) -> None:
	"""Verify navigation submenus checks radio and keepopen.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();calls=[];check=tk.BooleanVar(app,False);radio=tk.StringVar(app,'a')
	menu=Menu(app);child=Menu(menu)
	menu.add_command(label='Unavailable',state='disabled');menu.add_separator()
	menu.add_checkbutton(label='Checked',variable=check,keepopen=True)
	menu.add_cascade(label='Nested',menu=child)
	child.add_radiobutton(label='Choice B',variable=radio,value='b',command=lambda:calls.append('b'))
	menu.tk_popup(100,100);app.update();c=menu.controller;s=menu.surface
	key(c,'Down');assert s.active==2
	key(c,'Return');assert check.get() and c.is_open
	key(c,'Down');key(c,'Right');app.update()
	assert c.windows[1].visible and c.windows[1].active==0
	key(c,'Left');assert not c.windows[1].visible
	key(c,'Right');key(c,'Return');app.update()
	assert radio.get()=='b' and calls==['b'] and not c.is_open
	menu.destroy()


def test_theme_and_actual_named_font_changes_remeasure_once(app: Application) -> None:
	"""Verify theme and actual named font changes remeasure once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();menu=Menu(app)
	menu.add_command(label='A long menu label',description='A description and accelerator',accelerator='Ctrl+Shift+M')
	menu.tk_popup(150,120);app.update();surface=menu.surface
	style=ttk.Style(app);old=style.lookup('TLabel','font');face=font.Font(app,family='sans',size=10)
	try:
		style.configure('TLabel',font=face);menu.controller.repaint();app.update()
		height=surface.height;count=surface.render_count;before=appearance(app)
		face.configure(size=24);assert appearance(app)!=before
		menu.controller.theme_changed();menu.controller.theme_changed();app.update()
		assert surface.height>=height and surface.render_count==count+1
		assert surface.face.cget('size')==24
		count=surface.render_count;menu.controller.theme_changed();app.update()
		assert surface.render_count==count
	finally:
		menu.unpost();style.configure('TLabel',font=old);menu.destroy()


def test_tall_menu_keyboard_scrolls_and_batch_edits_paint_once(app: Application) -> None:
	"""Verify tall menu keyboard scrolls and batch edits paint once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();menu=Menu(app)
	with menu.batch_update():
		for i in range(120):menu.add_command(label=f'Item {i:03d}')
	menu.tk_popup(app.winfo_screenwidth()-5,app.winfo_screenheight()-5);app.update();surface=menu.surface
	assert surface.winfo_rootx()+surface.winfo_width()<=app.winfo_screenwidth()
	assert surface.winfo_rooty()+surface.winfo_height()<=app.winfo_screenheight()
	key(menu.controller,'End');app.update()
	assert surface.active==119 and surface.canvas.canvasy(0)>0
	count=surface.render_count
	with menu.batch_update():
		menu.entryconfigure(0,label='Changed one');menu.entryconfigure(1,label='Changed two')
	assert surface.render_count==count+1
	key(menu.controller,'Home');assert surface.active==0
	menu.destroy();assert not menu.controller.is_open and app.grab_current() is None


def test_modal_grab_and_focus_restored_before_callback(app: Application) -> None:
	"""Verify modal grab and focus restored before callback.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();dialog=tk.Toplevel(app);field=ttk.Entry(dialog);field.pack();dialog.update();dialog.grab_set();field.focus_force();app.update()
	seen=[];menu=Menu(dialog)
	menu.add_command(label='Apply',command=lambda:seen.append((app.grab_current(),app.focus_get())))
	menu.tk_popup(100,100);app.update();key(menu.controller,'Down');key(menu.controller,'Return');app.update()
	assert seen==[(dialog,field)]
	dialog.grab_release();dialog.destroy()


def test_dynamic_menu_and_destroy_cancel_pending_work(app: Application) -> None:
	"""Verify dynamic menu and destroy cancel pending work.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();menu=Menu(app)
	menu.postcommand=lambda:menu.add_command(label='Generated')
	menu.tk_popup(90,90);app.update();assert menu.winfo_ismapped()
	menu.controller.theme_changed();menu.destroy();app.update()
	assert not app._menu_session.is_open and app.grab_current() is None


def test_deleting_visible_items_preserves_valid_selection_and_cleans_traces(app: Application) -> None:
	"""Verify deleting visible items preserves valid selection and cleans traces.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();menu=Menu(app);value=tk.BooleanVar(app,False)
	menu.add_checkbutton(label='First',variable=value);menu.add_command(label='Second')
	menu.tk_popup(100,100);app.update();key(menu.controller,'End')
	menu.delete(0);assert not menu.traces and menu.surface.active is None
	menu.delete(0,'end');assert not menu.controller.is_open
	value.set(True);menu.destroy()


def test_alt_mnemonic_switches_open_bar_and_f10_closes(app: Application) -> None:
	"""Verify alt mnemonic switches open bar and f10 closes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();bar=app.menu_widget;bar.open(0)
	bar.controller.key(SimpleNamespace(keysym='e',char='e',state=8))
	assert bar.active==1 and bar.controller.windows[0].menu is bar.items[1]['menu']
	key(bar.controller,'F10');assert not bar.controller.is_open
