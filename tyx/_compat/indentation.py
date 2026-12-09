"""Compatibility import for ``tyx.ui.editor.indentation``."""
from importlib import import_module as _import_module
import sys as _sys
_sys.modules[__name__] = _import_module("tyx.ui.editor.indentation")
