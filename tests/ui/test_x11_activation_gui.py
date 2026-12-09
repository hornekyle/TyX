"""Verify EWMH activation messages without a window manager.

Verify actual EWMH client messages without needing a running window
manager.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import ctypes as c
import ctypes.util
import os
import time
from tests.ui.test_gui import app,pytestmark
from tyx.platform.global_menu import client_window
from tyx.platform.x11_activation import activate_client, Event


def test_activation_notifies_window_manager_with_timestamp_and_real_client(app: Application) -> None:
	"""Verify activation notifies window manager with timestamp and real client.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update()
	x=c.CDLL(ctypes.util.find_library('X11'));pointer=c.c_void_p;ulong=c.c_ulong
	x.XOpenDisplay.argtypes=[c.c_char_p];x.XOpenDisplay.restype=pointer
	x.XCloseDisplay.argtypes=[pointer]
	x.XDefaultRootWindow.argtypes=[pointer];x.XDefaultRootWindow.restype=ulong
	x.XSelectInput.argtypes=[pointer,ulong,c.c_long]
	x.XSync.argtypes=[pointer,c.c_int]
	x.XPending.argtypes=[pointer];x.XNextEvent.argtypes=[pointer,c.POINTER(Event)]
	x.XInternAtom.argtypes=[pointer,c.c_char_p,c.c_int];x.XInternAtom.restype=ulong
	display=x.XOpenDisplay(os.environ['DISPLAY'].encode());assert display
	try:
		root=x.XDefaultRootWindow(display);x.XSelectInput(display,root,1<<19);x.XSync(display,False)
		window=client_window(app);assert activate_client(window)
		events=[];until=time.monotonic()+1
		while time.monotonic()<until:
			while x.XPending(display):
				event=Event();x.XNextEvent(display,c.byref(event));events.append(event)
			if any(e.client.type==33 for e in events):break
			time.sleep(.01)
		message=next(e.client for e in events if e.client.type==33)
		assert message.message_type==x.XInternAtom(display,b'_NET_ACTIVE_WINDOW',False)
		assert message.window==window and message.format==32
		assert message.data.longs[0]==1 and message.data.longs[1]>0
		assert not any(e.client.type==19 for e in events) # No helper was mapped.
	finally:x.XCloseDisplay(display)
