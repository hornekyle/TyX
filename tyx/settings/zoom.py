"""Shared document zoom limits and discrete ten-percent steps."""
from __future__ import annotations

import math

MIN_ZOOM, MAX_ZOOM, ZOOM_STEP = 30, 400, 10


def normalize_zoom(value: float, *, minimum: int=MIN_ZOOM, maximum: int=MAX_ZOOM) -> int:
	"""Snap to the nearest supported zoom, with half steps rounded upward.

	Parameters
	----------
	value : float
		Requested document zoom percentage.
	minimum : int, optional
		Lowest permitted zoom. Defaults to 30.
	maximum : int, optional
		Highest permitted zoom. Defaults to 400.

	Returns
	-------
	int
		Supported zoom percentage, clamped and rounded to a ten-percent
		step.
	"""
	try:
		value = float(value)
	except (ValueError,TypeError,OverflowError):
		return 100
	if not math.isfinite(value):
		return 100
	return max(minimum,min(maximum,math.floor(value/ZOOM_STEP+.5)*ZOOM_STEP))
