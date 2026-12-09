"""Choose one startup screen before mapping either window."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import tkinter as tk


import re
import shutil
import subprocess


def monitor_at_pointer(output: str, pointer: tuple[int, ...]) -> tuple[int, ...] | None:
	"""Read RandR monitor rectangles, retaining negative desktop coordinates.

	Parameters
	----------
	output : str
		Output of ``xrandr --listmonitors`` to parse.
	pointer : tuple of int
		Pointer position ``(x, y)`` in desktop coordinates.

	Returns
	-------
	tuple of int or None
		Monitor ``(x, y, width, height)`` containing the pointer, if found.
	"""
	px,py=pointer
	for line in output.splitlines():
		match=re.search(r'\s(\d+)(?:/\d+)?x(\d+)(?:/\d+)?([+-]\d+)([+-]\d+)(?:\s|$)',line)
		if match:
			width,height,x,y=map(int,match.groups())
			if x<=px<x+width and y<=py<y+height:return x,y,width,height
	return None


def windows_work_area() -> tuple[Any, Any, Any, Any] | None:
	"""Return the windows work area for the position.

	Returns
	-------
	tuple[object, object, object, object] | None
		The windows work area for the position.
	"""
	import ctypes
	from ctypes import wintypes
	class MonitorInfo(ctypes.Structure):
		_fields_=[('size',wintypes.DWORD),('monitor',wintypes.RECT),('work',wintypes.RECT),('flags',wintypes.DWORD)]
	user=ctypes.WinDLL('user32',use_last_error=True)
	user.GetCursorPos.argtypes=[ctypes.POINTER(wintypes.POINT)]
	user.GetCursorPos.restype=wintypes.BOOL
	user.MonitorFromPoint.argtypes=[wintypes.POINT,wintypes.DWORD]
	user.MonitorFromPoint.restype=wintypes.HANDLE
	user.GetMonitorInfoW.argtypes=[wintypes.HANDLE,ctypes.POINTER(MonitorInfo)]
	user.GetMonitorInfoW.restype=wintypes.BOOL
	point=wintypes.POINT();info=MonitorInfo();info.size=ctypes.sizeof(info)
	if user.GetCursorPos(ctypes.byref(point)):
		monitor=user.MonitorFromPoint(point,2)
		if monitor and user.GetMonitorInfoW(monitor,ctypes.byref(info)):
			r=info.work
			return r.left,r.top,r.right-r.left,r.bottom-r.top
	return None


def startup_area(root: tk.Tk) -> tuple[int, ...]:
	"""Prefer the pointer's monitor, with a dependency-free Tk desktop fallback.

	Parameters
	----------
	root : tkinter.Tk
		Application interpreter owning the affected widgets.

	Returns
	-------
	tuple of int
		Startup screen/work-area rectangle as ``(x, y, width, height)``.
	"""
	fallback=(root.winfo_vrootx(),root.winfo_vrooty(),root.winfo_vrootwidth(),root.winfo_vrootheight())
	try:
		backend=root.tk.call('tk','windowingsystem')
		if backend=='win32':return windows_work_area() or fallback
		if backend=='x11':
			command=shutil.which('xrandr')
			if command:
				result=subprocess.run([command,'--listmonitors'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
					text=True,timeout=.3,check=False,shell=False)
				if not result.returncode:return monitor_at_pointer(result.stdout,root.winfo_pointerxy()) or fallback
	except (OSError,ValueError,AttributeError,subprocess.TimeoutExpired):pass
	return fallback
