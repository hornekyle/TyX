"""Per-parse boundary memoization; never retain source buffers between parses."""
from __future__ import annotations
from typing import TYPE_CHECKING, TypeVar, cast

if TYPE_CHECKING:
	from tyx.core.source_types import Span


from collections.abc import Callable
from contextvars import ContextVar
from functools import wraps


ParseState = tuple[str, dict[tuple[str, int], object], set['Span']]
boundaries: ContextVar[ParseState | None] = ContextVar('typst_parse_boundaries', default=None)
Boundary = TypeVar('Boundary')


def cached_boundary(function: Callable[[str, int], Boundary]) -> Callable[[str, int], Boundary]:
	"""Memoize delimiter-boundary results for repeated source scans.

	Parameters
	----------
	function : Callable[[str, int], Boundary]
		Callable that supplies the operation result.

	Returns
	-------
	Callable[[str, int], Boundary]
		Value produced by the requested operation.
	"""
	@wraps(function)
	def cached(source: str, start: int) -> Boundary:
		"""Return the cached for the cached boundary.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		start : int
			Inclusive start of the affected range.

		Returns
		-------
		Boundary
			The cached for the cached boundary.
		"""
		active = boundaries.get()
		if active is None or active[0] is not source: return function(source, start)
		key = function.__name__, start
		if key not in active[1]: active[1][key] = function(source, start)
		# Each cache key belongs to this decorated function and its return type.
		return cast(Boundary, active[1][key])
	return cached
