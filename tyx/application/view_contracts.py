"""Toolkit-free capability needed to register a view with a document."""
from __future__ import annotations
from typing import Protocol, TypeVar


class RegisteredView(Protocol):
	"""Expose an owning session token without requiring widget capabilities."""
	@property
	def session(self) -> object: ...


ViewT=TypeVar('ViewT',bound=RegisteredView)
