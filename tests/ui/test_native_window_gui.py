"""Real native property checks and read-only handling of WM-owned state."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


import os
import struct
from tests.ui.test_gui import app,wait_for,pytestmark
from tyx.platform.native_window import Connection, APP_ID, WM_CLASS
from tyx.platform.global_menu import client_window


def test_main_window_and_leader_have_stable_native_identity(app: Application) -> None:
	"""Verify main window and leader have stable native identity.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();app.native_window.refresh()
	with Connection() as x:
		window,screen=x.client(app.winfo_id())
		assert window==client_window(app) and window!=app.winfo_id()
		assert x.get(window,'WM_CLASS')[2]==WM_CLASS
		assert x.get(window,'_KDE_NET_WM_DESKTOP_FILE')[2].decode()==APP_ID
		assert x.numbers(window,'_NET_WM_PID')==(os.getpid(),)
		assert x.numbers(window,'_NET_WM_WINDOW_TYPE')==(x.atom('_NET_WM_WINDOW_TYPE_NORMAL'),)
		hints=x.numbers(window,'WM_HINTS');assert hints[0]&64
		assert x.numbers(window,'WM_CLIENT_LEADER')==(hints[8],)
		assert x.get(hints[8],'_KDE_NET_WM_DESKTOP_FILE')[2].decode()==APP_ID
		protocols=x.numbers(window,'WM_PROTOCOLS')
		assert x.atom('WM_TAKE_FOCUS') in protocols and x.atom('WM_DELETE_WINDOW') in protocols
		assert x.get(window,'WM_TRANSIENT_FOR') is None
		count=app.native_window.write_count
		app.native_window.refresh();assert app.native_window.write_count==count
		assert x.client(0xdeadbeef) is None # Checked requests cannot abort Tk.
		assert x.get(0xdeadbeef,'WM_CLASS') is None


def test_maximized_focus_mismatch_repairs_once_without_faking_wm_state(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify maximized focus mismatch repairs once without faking wm state.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.platform import x11_activation
	app.deiconify();app.editor.focus_force();app.update();native=app.native_window;calls=[]
	monkeypatch.setattr(x11_activation,'activate_client',lambda window:calls.append(window) or True)
	with Connection() as x:
		window,screen=x.client(app.winfo_id())
		# These properties emulate a WM for this test; production only reads them.
		state=struct.pack('=II',x.atom('_NET_WM_STATE_MAXIMIZED_VERT'),x.atom('_NET_WM_STATE_MAXIMIZED_HORZ'))
		actions=struct.pack('=II',x.atom('_NET_WM_ACTION_CLOSE'),x.atom('_NET_WM_ACTION_MINIMIZE'))
		x.set(window,'_NET_WM_STATE','ATOM',32,state)
		x.set(window,'_NET_WM_ALLOWED_ACTIONS','ATOM',32,actions)
		x.set(screen,'_NET_ACTIVE_WINDOW','WINDOW',32,struct.pack('=I',0))
		native.refresh();assert calls==[window]
		native.refresh();assert calls==[window]
		assert x.get(window,'_NET_WM_STATE')[2]==state
		assert x.get(window,'_NET_WM_ALLOWED_ACTIONS')[2]==actions
		x.set(screen,'_NET_ACTIVE_WINDOW','WINDOW',32,struct.pack('=I',window))
		native.refresh();assert native.last_repair is None
		# A normal window never gets activation repairs from this adapter.
		x.set(window,'_NET_WM_STATE','ATOM',32,b'')
		x.set(screen,'_NET_ACTIVE_WINDOW','WINDOW',32,struct.pack('=I',0))
		native.refresh();assert calls==[window]


def test_modal_and_unfocused_windows_do_not_request_activation(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify modal and unfocused windows do not request activation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tkinter as tk
	from tyx.platform import x11_activation
	app.deiconify();app.update();calls=[]
	monkeypatch.setattr(x11_activation,'activate_client',lambda window:calls.append(window))
	with Connection() as x:
		window,screen=x.client(app.winfo_id())
		x.set(window,'_NET_WM_STATE','ATOM',32,struct.pack('=II',x.atom('_NET_WM_STATE_MAXIMIZED_VERT'),x.atom('_NET_WM_STATE_MAXIMIZED_HORZ')))
		x.set(screen,'_NET_ACTIVE_WINDOW','WINDOW',32,struct.pack('=I',0))
		dialog=tk.Toplevel(app);field=tk.Entry(dialog);field.pack();dialog.update();dialog.grab_set();field.focus_force();app.update()
		try:app.native_window.refresh();assert not calls
		finally:dialog.grab_release();dialog.destroy()


def test_maximized_repair_leaves_an_open_global_menu_alone(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify maximized repair leaves an open global menu alone.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.platform import x11_activation
	app.deiconify();app.editor.focus_force();app.update();calls=[]
	monkeypatch.setattr(x11_activation,'activate_client',lambda window:calls.append(window))
	with Connection() as x:
		window,screen=x.client(app.winfo_id())
		x.set(window,'_NET_WM_STATE','ATOM',32,struct.pack('=II',x.atom('_NET_WM_STATE_MAXIMIZED_VERT'),x.atom('_NET_WM_STATE_MAXIMIZED_HORZ')))
		x.set(screen,'_NET_ACTIVE_WINDOW','WINDOW',32,struct.pack('=I',0))
		app.global_menu.global_open_count=1
		app.native_window.refresh();assert not calls
		app.global_menu.global_open_count=0;app.global_menu.action_depth=1
		app.native_window.refresh();assert not calls
		app.global_menu.action_depth=0
		app.native_window.refresh();assert calls==[window]
