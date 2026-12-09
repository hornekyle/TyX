"""Native popup ownership keeps outside-click and keyboard dismissal working."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import ctypes as c
import ctypes.util
import os
from types import SimpleNamespace
import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.editor.spell_overlay import MarkedWord


def popup(app: Application) -> Any:
	"""Popup the spelling menu GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	app.deiconify();app.spell_enabled.set(True);app.spell_language='en_US'
	set_document(app,'mispellled word')
	editor=app.editor;overlay=editor.spelling
	editor.focus_force();app.update()
	overlay.document=app.document;overlay.language='en_US'
	editor.mark_set('test_first','1.0');editor.mark_set('test_last','1.10')
	record=MarkedWord(0,'test_first','test_last','mispellled',['misspelled'])
	overlay.records={0:record};overlay.mark_records={record.first:record,record.last:record}
	event=SimpleNamespace(x=5,y=5,x_root=editor.winfo_rootx()+25,y_root=editor.winfo_rooty()+25)
	overlay.popup(event,overlay.mistakes[0]);app.update()
	assert overlay.menu.winfo_ismapped()
	return overlay.menu


def native_click(x: int,y: int) -> None:
	"""Send real X input so Tk must route the click through the popup grab.

	Parameters
	----------
	x : int
		Horizontal screen coordinate for the native pointer click.
	y : int
		Vertical screen coordinate for the native pointer click.
	"""
	x11path=ctypes.util.find_library('X11');xtstpath=ctypes.util.find_library('Xtst')
	if not x11path or not xtstpath:pytest.skip('XTest is unavailable')
	x11=c.CDLL(x11path);xtst=c.CDLL(xtstpath)
	x11.XOpenDisplay.argtypes=[c.c_char_p];x11.XOpenDisplay.restype=c.c_void_p
	x11.XFlush.argtypes=[c.c_void_p];x11.XCloseDisplay.argtypes=[c.c_void_p]
	xtst.XTestFakeMotionEvent.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_int,c.c_ulong]
	xtst.XTestFakeButtonEvent.argtypes=[c.c_void_p,c.c_uint,c.c_int,c.c_ulong]
	display=x11.XOpenDisplay(os.environ['DISPLAY'].encode())
	assert display
	try:
		xtst.XTestFakeMotionEvent(display,-1,x,y,0)
		xtst.XTestFakeButtonEvent(display,1,True,0)
		xtst.XTestFakeButtonEvent(display,1,False,0)
		x11.XFlush(display)
	finally:x11.XCloseDisplay(display)


def test_clicking_outside_spelling_menu_dismisses_it(app: Application) -> None:
	"""Verify clicking outside spelling menu dismisses it.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	menu=popup(app)
	assert app.grab_current() is menu.surface
	native_click(menu.winfo_rootx()+menu.winfo_width()+30,menu.winfo_rooty()+10)
	wait_for(app,lambda:not menu.winfo_ismapped())
	assert app.grab_current() is None
	app.editor.focus_force();app.editor.insert('end-1c',' still editing')
	assert app.document.text.endswith(' still editing')


def test_escape_dismisses_spelling_menu_and_releases_grab(app: Application) -> None:
	"""Verify escape dismisses spelling menu and releases grab.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	menu=popup(app)
	menu.event_generate('<KeyPress-Escape>');app.update()
	assert not menu.winfo_ismapped() and app.grab_current() is None


def test_selecting_correction_dismisses_menu_and_edits_word(app: Application) -> None:
	"""Verify selecting correction dismisses menu and edits word.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	menu=popup(app)
	native_click(menu.winfo_rootx()+20,menu.winfo_rooty()+menu.yposition(0)+7)
	wait_for(app,lambda:app.document.text=='misspelled word')
	assert not menu.winfo_ismapped() and app.grab_current() is None
