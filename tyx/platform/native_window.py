"""Client-owned X11 identity hints and focused-maximized KWin reconciliation.

Window state and allowed actions belong to the window manager and are read
only. Checked XCB requests avoid process-wide Xlib error handlers for stale
windows.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tkinter
	import tkinter as tk


import ctypes as c
import ctypes.util
import os
import socket
import struct
import sys
from tkinter import TclError

from tyx.platform.application_identity import APP_ID
WM_CLASS=b'tyx\0TyX\0'


class Cookie(c.Structure):
	_fields_=[('sequence',c.c_uint)]


class InternReply(c.Structure):
	_fields_=[('response',c.c_ubyte),('pad',c.c_ubyte),('sequence',c.c_ushort),('length',c.c_uint),('atom',c.c_uint)]


class TreeReply(c.Structure):
	_fields_=[('response',c.c_ubyte),('pad',c.c_ubyte),('sequence',c.c_ushort),('length',c.c_uint),('root',c.c_uint),('parent',c.c_uint),('children',c.c_ushort),('padding',c.c_ubyte*14)]


class PropertyReply(c.Structure):
	_fields_=[('response',c.c_ubyte),('format',c.c_ubyte),('sequence',c.c_ushort),('length',c.c_uint),('type',c.c_uint),('bytes_after',c.c_uint),('value_len',c.c_uint),('padding',c.c_ubyte*12)]


class Connection:
	"""Short-lived checked XCB connection, used only on native window events."""
	def __init__(self) -> None:
		"""Initialize the connection."""
		library=ctypes.util.find_library('xcb')
		if not library:raise OSError('libxcb is unavailable')
		self.x = c.CDLL(library); self.free = c.CDLL(None).free; self.free.argtypes=[c.c_void_p];self.free.restype=None
		x=self.x;p=c.c_void_p;u=c.c_uint
		for name,args,result in (
			('xcb_connect',[c.c_char_p,c.POINTER(c.c_int)],p),
			('xcb_connection_has_error',[p],c.c_int),('xcb_disconnect',[p],None),('xcb_flush',[p],c.c_int),
			('xcb_intern_atom',[p,c.c_ubyte,c.c_ushort,c.c_char_p],Cookie),
			('xcb_intern_atom_reply',[p,Cookie,c.POINTER(p)],p),
			('xcb_query_tree',[p,u],Cookie),('xcb_query_tree_reply',[p,Cookie,c.POINTER(p)],p),
			('xcb_get_property',[p,c.c_ubyte,u,u,u,u,u],Cookie),('xcb_get_property_reply',[p,Cookie,c.POINTER(p)],p),
			('xcb_get_property_value',[p],p),('xcb_get_property_value_length',[p],c.c_int),
			('xcb_change_property_checked',[p,c.c_ubyte,u,u,u,c.c_ubyte,u,p],Cookie),
			('xcb_request_check',[p,Cookie],p)):
			function=getattr(x,name);function.argtypes=args;function.restype=result
		self.conn = x.xcb_connect(os.environ.get('DISPLAY','').encode(),None); self.atoms = {}
		if not self.conn or x.xcb_connection_has_error(self.conn):
			if self.conn:x.xcb_disconnect(self.conn)
			raise OSError('Cannot connect to X11')

	def __enter__(self) -> Connection:
		"""Return this instance for context-managed resource use.

		Returns
		-------
		Connection
			This instance for context-managed resource use.
		"""
		return self
	def __exit__(self,*args: None) -> None:
		"""Release resources when leaving the managed context.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		"""
		self.x.xcb_disconnect(self.conn)
	def reply(self,name: str,cookie: Cookie) -> int | None:
		"""Return the reply for the connection.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		cookie : Cookie
			Cookie used by this operation.

		Returns
		-------
		int | None
			The reply for the connection.
		"""
		error=c.c_void_p();reply=getattr(self.x,name)(self.conn,cookie,c.byref(error))
		if error:
			self.free(error)
			if reply:self.free(reply)
			return None
		return reply
	def atom(self,name: str) -> int:
		"""Return the atom for the connection.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		int
			The atom for the connection.
		"""
		if name not in self.atoms:
			value=name.encode();reply=self.reply('xcb_intern_atom_reply',self.x.xcb_intern_atom(self.conn,False,len(value),value))
			if not reply:raise OSError('Cannot intern X11 atom')
			try:self.atoms[name]=c.cast(reply,c.POINTER(InternReply)).contents.atom
			finally:self.free(reply)
		return self.atoms[name]
	def client(self,inner: int) -> tuple[int, int] | None:
		"""Return the client for the connection.

		Parameters
		----------
		inner : int
			Inner used by this operation.

		Returns
		-------
		tuple[int, int] | None
			The client for the connection.
		"""
		reply=self.reply('xcb_query_tree_reply',self.x.xcb_query_tree(self.conn,inner))
		if not reply:return None
		try:
			tree=c.cast(reply,c.POINTER(TreeReply)).contents
			return (inner if tree.parent==tree.root else tree.parent),tree.root
		finally:self.free(reply)
	def get(self,window: int,name: str) -> tuple[int, int, bytes] | None:
		"""Get the connection.

		Parameters
		----------
		window : int
			Window used by this operation.
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		tuple[int, int, bytes] | None
			Collected values in the order and structure defined by this
			operation.
		"""
		reply=self.reply('xcb_get_property_reply',self.x.xcb_get_property(self.conn,False,window,self.atom(name),0,0,4096))
		if not reply:return None
		try:
			props=c.cast(reply,c.POINTER(PropertyReply)).contents
			if not props.type:return None
			return props.type,props.format,c.string_at(self.x.xcb_get_property_value(reply),self.x.xcb_get_property_value_length(reply))
		finally:self.free(reply)
	def set(self,window: int,name: str,kind: str,format: int,value: bytes) -> bool:
		"""Set the connection.

		Parameters
		----------
		window : int
			Window used by this operation.
		name : str
			Name of the requested item, field or resource.
		kind : str
			Category identifying the source construct or requested operation.
		format : int
			Output or input data format identifier.
		value : bytes
			Value to validate, assign or convert.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		desired=(self.atom(kind),format,value)
		if self.get(window,name)==desired:return False
		buffer=c.create_string_buffer(value)
		cookie=self.x.xcb_change_property_checked(self.conn,0,window,self.atom(name),desired[0],format,len(value)//(format//8),buffer)
		error=self.x.xcb_request_check(self.conn,cookie)
		if error:self.free(error);return False
		return True
	def numbers(self,window: int,name: str) -> tuple[int, ...]:
		"""Return the numbers for the connection.

		Parameters
		----------
		window : int
			Window used by this operation.
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		tuple[int, ...]
			The numbers for the connection.
		"""
		value=self.get(window,name)
		return tuple(v[0] for v in struct.iter_unpack('=I',value[2])) if value and value[1]==32 else ()


class NativeWindow:
	"""Maintain application identity without polling, remapping or fake WM state.

	Parameters
	----------
	root : tkinter.Tk
		Application interpreter owning the affected widgets.
	"""
	def __init__(self,root: tk.Tk) -> None:
		"""Initialize the native window.

		Parameters
		----------
		root : tk.Tk
			Root directory or owning application for this operation.
		"""
		self.root = root; self.timer = None; self.bindings = []; self.closed = False
		self.last_repair = None; self.write_count = 0; self.last_snapshot = {}
		self.enabled = sys.platform=='linux' and root.tk.call('tk','windowingsystem')=='x11'
		if not self.enabled:return
		root.wm_attributes('-type','normal')
		root.wm_group(root)
		root.protocol('WM_TAKE_FOCUS',self.take_focus)
		for name in ('<Map>','<Configure>','<FocusIn>','<FocusOut>'):
			self.bindings.append((name,root.bind(name,self.event,add=True)))
		self.schedule()

	def event(self,event: tkinter.Event) -> None:
		"""Refresh native window identity after a window-system event.

		Parameters
		----------
		event : tkinter.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.type.name in ('Map','Configure') and event.widget is not self.root:return
		self.schedule()
	def schedule(self) -> None:
		"""Schedule deferred native window work without duplicating its timer."""
		if not self.closed and self.timer is None:self.timer=self.root.after(75,self.refresh)
	def take_focus(self) -> None:
		"""Take the focus."""
		if self.closed or getattr(self.root,'_closing',False):return
		grab=self.root.grab_current();top=grab.winfo_toplevel() if grab is not None else self.root
		target=top.focus_lastfor() or top
		if target.winfo_exists():target.focus_set()
	def refresh(self) -> None:
		"""Refresh the native window from its current state."""
		self.timer=None
		if self.closed or not self.root.winfo_ismapped():return
		try:
			with Connection() as x:
				client=x.client(self.root.winfo_id())
				if client is None:return
				window,screen=client
				hints=x.numbers(window,'WM_HINTS')
				leader=hints[8] if len(hints)>8 and hints[0]&64 and hints[8] else window
				properties={
					'WM_CLASS':('STRING',8,WM_CLASS),
					'WM_CLIENT_MACHINE':('STRING',8,socket.gethostname().encode()),
					'WM_CLIENT_LEADER':('WINDOW',32,struct.pack('=I',leader)),
					'WM_WINDOW_ROLE':('STRING',8,b'tyx-main'),
					'_NET_WM_PID':('CARDINAL',32,struct.pack('=I',os.getpid())),
					'_NET_WM_WINDOW_TYPE':('ATOM',32,struct.pack('=I',x.atom('_NET_WM_WINDOW_TYPE_NORMAL'))),
					'_KDE_NET_WM_DESKTOP_FILE':('UTF8_STRING',8,APP_ID.encode())}
				for name,value in properties.items():self.write_count+=x.set(window,name,*value)
				# Keep the ICCCM group leader and client leader consistent.
				if leader!=window:
					for name in ('WM_CLASS','WM_CLIENT_MACHINE','WM_CLIENT_LEADER','_NET_WM_PID','_KDE_NET_WM_DESKTOP_FILE'):
						self.write_count+=x.set(leader,name,*properties[name])
				states=x.numbers(window,'_NET_WM_STATE');active=x.numbers(screen,'_NET_ACTIVE_WINDOW')
				maximized=all(x.atom(name) in states for name in ('_NET_WM_STATE_MAXIMIZED_VERT','_NET_WM_STATE_MAXIMIZED_HORZ'))
				self.last_snapshot=dict(window=window,active_window=active[0] if active else None,maximized=maximized,states=states,allowed_actions=x.numbers(window,'_NET_WM_ALLOWED_ACTIONS'))
				focus=self.root.focus_get();focused=focus is not None and focus.winfo_toplevel() is self.root
				menus=getattr(self.root,'global_menu',None);local=getattr(self.root,'_menu_session',None)
				busy=bool(menus and (menus.global_open_count or menus.action_depth)) or bool(local and local.is_open)
				mismatch=maximized and focused and bool(active) and active[0]!=window and self.root.grab_current() is None and not busy
				key=(window,active[0]) if mismatch else None
				if key is not None and key!=self.last_repair:
					self.last_repair=key
					from tyx.platform.x11_activation import activate_client
					activate_client(window)
				elif not mismatch:self.last_repair=None
		except (OSError,AttributeError,TclError):pass # Identity support remains optional.

	def close(self) -> None:
		"""Close the native window and release its resources."""
		if self.closed:return
		self.closed=True
		if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
		for name,binding in self.bindings:self.root.unbind(name,binding)
		self.bindings.clear()
