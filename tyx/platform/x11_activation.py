"""Ask an EWMH window manager to activate an existing client window.

XSetInputFocus/focus_force alone does not update KWin's active-task
bookkeeping. This sends the standard application activation request
instead. No window is mapped, raised directly, or temporarily focused to
provoke a desktop update.
"""
from __future__ import annotations
import ctypes as c
import ctypes.util
import os


class ClientData(c.Union):
	_fields_=[('bytes',c.c_char*20),('shorts',c.c_short*10),('longs',c.c_long*5)]


class ClientMessage(c.Structure):
	_fields_=[('type',c.c_int),('serial',c.c_ulong),('send_event',c.c_int),('display',c.c_void_p),('window',c.c_ulong),('message_type',c.c_ulong),('format',c.c_int),('data',ClientData)]


class PropertyEvent(c.Structure):
	_fields_=[('type',c.c_int),('serial',c.c_ulong),('send_event',c.c_int),('display',c.c_void_p),('window',c.c_ulong),('atom',c.c_ulong),('time',c.c_ulong),('state',c.c_int)]


class Event(c.Union):
	_fields_=[('client',ClientMessage),('property',PropertyEvent),('padding',c.c_long*24)]


def activate_client(window: int) -> bool:
	"""Send _NET_ACTIVE_WINDOW with a fresh X server timestamp; return success.

	The tiny timestamp helper is never mapped, so KWin cannot treat it as an
	active application. Only the real client ID is named in the activation
	message.

	Parameters
	----------
	window : int
		Native X11 client window ID to activate.

	Returns
	-------
	bool
		Whether the native activation request was sent successfully.
	"""
	library=ctypes.util.find_library('X11')
	if not library:return False
	x=c.CDLL(library);pointer=c.c_void_p;ulong=c.c_ulong
	x.XOpenDisplay.argtypes=[c.c_char_p];x.XOpenDisplay.restype=pointer
	x.XCloseDisplay.argtypes=[pointer]
	x.XDefaultRootWindow.argtypes=[pointer];x.XDefaultRootWindow.restype=ulong
	x.XInternAtom.argtypes=[pointer,c.c_char_p,c.c_int];x.XInternAtom.restype=ulong
	x.XCreateSimpleWindow.argtypes=[pointer,ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_uint,ulong,ulong];x.XCreateSimpleWindow.restype=ulong
	x.XSelectInput.argtypes=[pointer,ulong,c.c_long]
	x.XChangeProperty.argtypes=[pointer,ulong,ulong,ulong,c.c_int,c.c_int,c.c_void_p,c.c_int]
	x.XWindowEvent.argtypes=[pointer,ulong,c.c_long,c.POINTER(Event)]
	x.XDestroyWindow.argtypes=[pointer,ulong]
	x.XSendEvent.argtypes=[pointer,ulong,c.c_int,c.c_long,c.POINTER(Event)]
	x.XFlush.argtypes=[pointer]
	display=x.XOpenDisplay(os.environ.get('DISPLAY','').encode())
	if not display:return False
	helper=0
	try:
		root=x.XDefaultRootWindow(display)
		helper=x.XCreateSimpleWindow(display,root,0,0,1,1,0,0,0)
		if not helper:return False
		x.XSelectInput(display,helper,1<<22)
		atom=x.XInternAtom(display,b'_TYX_TIMESTAMP',False)
		value=c.c_ubyte(1);x.XChangeProperty(display,helper,atom,19,8,0,c.byref(value),1)
		stamp=Event();x.XWindowEvent(display,helper,1<<22,c.byref(stamp))
		event=Event();message=event.client
		message.type=33;message.display=display;message.window=window
		message.message_type=x.XInternAtom(display,b'_NET_ACTIVE_WINDOW',False);message.format=32
		message.data.longs[0]=1 # EWMH source: application (not pager).
		message.data.longs[1]=stamp.property.time
		ok=x.XSendEvent(display,root,False,(1<<20)|(1<<19),c.byref(event))
		x.XFlush(display);return bool(ok)
	finally:
		if helper:x.XDestroyWindow(display,helper)
		x.XCloseDisplay(display)
