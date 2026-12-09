"""Compatibility import for ``tyx.platform.windows_installation``."""
from importlib import import_module as _import_module
import sys as _sys
_sys.modules[__name__] = _import_module("tyx.platform.windows_installation")
