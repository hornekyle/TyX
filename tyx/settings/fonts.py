"""Portable font preferences and validation without a Tk interpreter."""
from __future__ import annotations
from typing import TypedDict

class FontSpec(TypedDict):
	family: str
	size: int
	weight: str
	slant: str

DEFAULT_FONTS: dict[str, FontSpec] = {
	'math': dict(family='New Computer Modern Math', size=11, weight='normal', slant='roman'),
	'heading': dict(family='sans', size=15, weight='bold', slant='roman'),
	'body': dict(family='serif', size=11, weight='normal', slant='roman'),
	'raw': dict(family='mono', size=11, weight='normal', slant='roman'),
}

GENERIC_FAMILIES = {
	'sans': ('Noto Sans', 'DejaVu Sans', 'Liberation Sans', 'Arial', 'Helvetica'),
	'serif': ('Noto Serif', 'DejaVu Serif', 'Liberation Serif', 'Times New Roman', 'Latin Modern Roman', 'URW Palladio L', 'Times'),
	'mono': ('Noto Sans Mono', 'DejaVu Sans Mono', 'Liberation Mono', 'Consolas', 'Menlo', 'Courier New'),
}

def validate_fonts(values: object) -> dict[str, FontSpec]:
	"""Validate font roles and fill missing attributes from the defaults.

	Parameters
	----------
	values : object
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, FontSpec]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values, dict) or set(values)-DEFAULT_FONTS.keys(): raise ValueError('Unknown editor font setting.')
	result: dict[str, FontSpec] = {}
	for role, default in DEFAULT_FONTS.items():
		value = values.get(role, {})
		if not isinstance(value, dict) or set(value)-default.keys(): raise ValueError('Invalid editor font setting.')
		value = {**default, **value}
		if not isinstance(value['family'], str) or not value['family'].strip(): raise ValueError('Choose a font family.')
		if isinstance(value['size'], bool) or not isinstance(value['size'], int) or not 6 <= value['size'] <= 72: raise ValueError('Font sizes must be whole numbers from 6 to 72 points.')
		if value['weight'] not in ('normal','bold') or value['slant'] not in ('roman','italic'): raise ValueError('Choose a valid font style.')
		value['family'] = value['family'].strip()
		result[role] = FontSpec(family=value['family'], size=value['size'], weight=value['weight'], slant=value['slant'])
	return result
