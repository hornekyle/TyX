"""Compatibility import for ``tyx.platform.x11_activation``."""
from importlib import import_module as _import_module
import sys as _sys
_sys.modules[__name__] = _import_module("tyx.platform.x11_activation")
