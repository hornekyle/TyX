"""Shared validation for persisted and command-line preview concurrency."""
from __future__ import annotations

DEFAULT_RENDER_THREADS = 4
MAX_RENDER_THREADS = 64


def validate_render_threads(value: int) -> int:
	"""Return a whole thread count from one through sixty-four.

	Parameters
	----------
	value : int
		Requested count; must be a non-Boolean integer from 1 through 64.

	Returns
	-------
	int
		Validated rendering thread count.
	"""
	if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_RENDER_THREADS:
		raise ValueError(f'Render threads must be a whole number from 1 to {MAX_RENDER_THREADS}.')
	return value
