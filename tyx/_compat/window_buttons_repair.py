"""Compatibility import for ``tyx.platform.window_buttons_repair``."""
from importlib import import_module as _import_module
import sys as _sys
_sys.modules[__name__] = _import_module("tyx.platform.window_buttons_repair")
