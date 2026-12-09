"""Validated, portable dock dimensions stored with application preferences."""
from __future__ import annotations
import re

DEFAULT_SIZES={'left':275,'right':275,'top':190,'bottom':190}
PANEL_NAMES={'references','outline','build_output','find_replace','archive'}
GEOMETRY=re.compile(r'(\d+)x(\d+)(?:([+-]\d+)([+-]\d+))?\Z')


def validate_sizes(values: dict[str, int]) -> dict[str, int]:
	"""Validate dock dimensions and fill omitted edges from the defaults.

	Parameters
	----------
	values : dict[str, int]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, int]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values,dict) or set(values)-DEFAULT_SIZES.keys():raise ValueError('Unknown dock edge size.')
	result=DEFAULT_SIZES.copy()
	for key,value in values.items():
		if isinstance(value,bool) or not isinstance(value,int) or not 80<=value<=16000:raise ValueError('Dock sizes must be whole pixels between 80 and 16000.')
		result[key]=value
	return result


def validate_geometries(values: dict[str, str]) -> dict[str, str]:
	"""Validate saved floating-panel sizes and screen positions.

	Parameters
	----------
	values : dict[str, str]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, str]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values,dict) or set(values)-PANEL_NAMES:raise ValueError('Unknown floating panel.')
	for value in values.values():
		match=GEOMETRY.fullmatch(value) if isinstance(value,str) else None
		if not match or not all(80<=int(size)<=16000 for size in match.groups()[:2]):raise ValueError('Invalid floating panel size.')
		if any(offset is not None and abs(int(offset))>64000 for offset in match.groups()[2:]):raise ValueError('Invalid floating panel position.')
	return values.copy()
