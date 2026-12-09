"""User-selectable editor fonts with portable sans, serif and mono defaults."""
from __future__ import annotations
from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
	import tkinter as tk
	import tyx.ui.app


from tyx.settings.fonts import FontSpec, DEFAULT_FONTS, GENERIC_FAMILIES, validate_fonts
from tkinter import font


def available_families(root: tk.Tk,*,refresh: bool=False) -> dict[str, str]:
	"""Enumerate installed font families once per Tk interpreter.

	Parameters
	----------
	root : tkinter.Tk
		Application interpreter owning the affected widgets.
	refresh : bool, optional
		Re-enumerate installed font families instead of using the
		interpreter cache. Defaults to ``False``.

	Returns
	-------
	dict of str to str
		Case-folded family names mapped to their installed spellings.
	"""
	owner=root._root()
	if refresh and hasattr(owner,'_monospaced_fonts'):owner._monospaced_fonts.clear()
	if refresh or not hasattr(owner,'_editor_font_families'):
		owner._editor_font_families={family.casefold():family for family in font.families(root)}
	return owner._editor_font_families


def resolve_family(root: tyx.ui.app.Application, name: str) -> str:
	"""Resolve the family.

	Parameters
	----------
	root : tyx.ui.app.Application
		Root directory or owning application for this operation.
	name : str
		Name of the requested item, field or resource.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	if name not in GENERIC_FAMILIES: return name
	available = available_families(root)
	for candidate in GENERIC_FAMILIES[name]:
		if candidate.casefold() in available: return available[candidate.casefold()]
	return font.nametofont('TkFixedFont' if name=='mono' else 'TkDefaultFont',root=root).actual('family')


def font_spec(root: tyx.ui.app.Application, role: str) -> dict[str, int | str]:
	"""Return the font spec for the fonts.

	Parameters
	----------
	root : tyx.ui.app.Application
		Root directory or owning application for this operation.
	role : str
		Named editor color, font or formatting role.

	Returns
	-------
	dict[str, int | str]
		The font spec for the fonts.
	"""
	value = root.preferences.editor_fonts[role].copy()
	value['family'] = resolve_family(root, value['family'])
	if role == 'raw' and not monospaced(root,value['family']): value['family'] = resolve_family(root,'mono')
	return value


def monospaced(root: tyx.ui.app.Application, family: str) -> bool:
	"""Return the monospaced for the fonts.

	Parameters
	----------
	root : tyx.ui.app.Application
		Root directory or owning application for this operation.
	family : str
		Family used by this operation.

	Returns
	-------
	bool
		The monospaced for the fonts.
	"""
	owner=root._root();resolved=resolve_family(root,family);key=resolved.casefold()
	if not hasattr(owner,'_monospaced_fonts'):owner._monospaced_fonts={}
	if key not in owner._monospaced_fonts:
		probe=font.Font(root=root,family=resolved,size=11)
		owner._monospaced_fonts[key]=bool(probe.metrics('fixed'))
	return owner._monospaced_fonts[key]


__all__ = ['DEFAULT_FONTS', 'FontSpec', 'GENERIC_FAMILIES', 'available_families', 'font_spec', 'monospaced', 'resolve_family', 'validate_fonts']
