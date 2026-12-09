"""Shared desktop application identity for native launchers and windows."""
from __future__ import annotations

APP_ID='org.tyx.TyX'


def set_windows_app_id() -> None:
	"""Set the windows app id."""
	import ctypes
	from ctypes import wintypes
	function=ctypes.WinDLL('shell32',use_last_error=True).SetCurrentProcessExplicitAppUserModelID
	function.argtypes=[wintypes.LPCWSTR];function.restype=ctypes.c_long
	result=function(APP_ID)
	if result<0:raise OSError(f'Windows application identity failed: HRESULT {result & 0xffffffff:08x}')
