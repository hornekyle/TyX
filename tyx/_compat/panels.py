"""Compatibility import for ``tyx.ui.panels.navigation``."""
from importlib import import_module as _import_module
import sys as _sys
_sys.modules[__name__] = _import_module("tyx.ui.panels.navigation")
