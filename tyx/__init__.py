"""TyX: ordinary Typst source with a Tkinter writing view."""
from __future__ import annotations

__version__ = "0.57.2"

# Search isolated legacy shims only when an old module path is requested.
__path__: list[str]
__path__.append(__path__[0] + "/_compat")
