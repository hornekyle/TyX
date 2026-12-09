"""Toolkit-free capability needed to register a view with a document."""
from __future__ import annotations
from typing import Protocol, TypeVar


class RegisteredView(Protocol):
	"""Expose an owning session token without requiring widget capabilities."""
	@property
	def session(self) -> object:
		"""Return the shared document session associated with this view.

		Returns
		-------
		object
			The shared document session associated with this view.
		"""
		...


ViewT=TypeVar('ViewT',bound=RegisteredView)
