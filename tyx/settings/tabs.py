"""Tab-stop preferences and whitespace measurement without widgets."""
from __future__ import annotations
import math

DEFAULT_TAB_WIDTH = 2.0

MIN_TAB_WIDTH = 1.0

MAX_TAB_WIDTH = 16.0

def validate_tab_width(value: float) -> float:
	"""Validate the editor tab width measured in font-relative em units.

	Parameters
	----------
	value : float
		Value to validate, assign or convert.

	Returns
	-------
	float
		Validated values with supported defaults and normalization applied.
	"""
	if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not MIN_TAB_WIDTH <= value <= MAX_TAB_WIDTH:
		raise ValueError('Tab width must be a number from 1 to 16 em.')
	return float(value)

def indent_columns(prefix: str, width: float=DEFAULT_TAB_WIDTH, space_width: float=0.5) -> float:
	"""Measure whitespace in any consistent unit, advancing tabs to stops.

	Parameters
	----------
	prefix : str
		Leading spaces and tabs to measure.
	width : float, optional
		Distance between tab stops in the selected measurement units.
	space_width : float, optional
		Advance of one space in the selected measurement units. Defaults to
		``0.5``.

	Returns
	-------
	float
		Position after consuming the whitespace prefix.
	"""
	position = 0.0
	for char in prefix:
		if char == '\t': position = (math.floor((position + 1e-9) / width) + 1) * width
		elif char == ' ': position += space_width
	return position
