"""Presentation capability needed to display a rendered preview."""
from __future__ import annotations
from typing import Protocol


class PreviewView(Protocol):
	"""Supply scale without requiring a document view or any Tk widgets."""
	@property
	def zoom(self) -> int:
		"""Return the zoom for the preview view.

		Returns
		-------
		int
			The zoom for the preview view.
		"""
		...
