"""Immutable source ranges shared by recognizers, documents and views."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class Span:
	"""A half-open Python character range in the original source.

	Parameters
	----------
	start : int
		Inclusive Python character offset where scanning or editing begins.
	end : int
		Exclusive Python character offset where the source range ends.
	kind : str
		Scanner token or structural target category.
	name : str, optional
		Literal label or command name, without its Typst delimiters.
		Defaults to ``''``.
	"""

	start: int
	end: int
	kind: str
	name: str = ""

@dataclass(frozen=True)
class Target:
	"""A referenceable source element, with or without a label.

	Parameters
	----------
	span : Span
		Half-open source range of the component or field.
	label : Span or None
		Associated literal label range, if the element is labeled.
	description : str
		Human-readable description of the indexed target.
	"""

	span: Span
	label: Span | None
	description: str

	@property
	def kind(self) -> str:
		"""Return the navigation target category for its source span.

		Returns
		-------
		str
			The navigation target category for its source span.
		"""
		return self.span.kind
