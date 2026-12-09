"""Explicit registrations connecting render requests to GUI targets."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tkinter as tk
	from tyx.services.rendering import Request, Result


@dataclass
class PreviewBinding:
	"""One live preview target and the request currently assigned to it.

	Parameters
	----------
	widget : tkinter.Widget
		GUI widget presenting this preview.
	key : str or None
		Current content-derived cache key, absent for disabled previews.
	populated : bool, optional
		Whether the current request has already been presented.
	request : Request or None, optional
		Immutable worker input for this target.
	sink : callable, optional
		Specialized result presenter for a block preview.
	"""
	widget: tk.Widget
	key: str | None = None
	populated: bool = False
	request: Request | None = None
	sink: Callable[[Result], None] | None = None

	def reset(self, request: Request | None, *, ready: bool = False) -> None:
		"""Reset the preview binding.

		Parameters
		----------
		request : Request | None
			Request describing the work or resource to process.
		ready : bool, optional
			Whether to enable ready for this operation.
		"""
		self.request = request
		self.key = request.key if request is not None else None
		self.populated = ready

	def __iter__(self) -> Iterator[object]:
		# Retain tuple iteration for older inspection tools; new code uses fields.
		"""Return an iterator over the values represented by this instance.

		Yields
		------
		object
			An iterator over the values represented by this instance.
		"""
		yield self.widget
		yield self.key
		yield self.populated
