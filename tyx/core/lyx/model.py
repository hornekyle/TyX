"""Immutable, source-preserving records for native LyX inspection."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator, Literal


@dataclass(frozen=True)
class Diagnostic:
	"""One structural or compatibility finding.

	Parameters
	----------
	severity : str
		Error, warning or informational classification.
	code : str
		Stable machine-readable identifier.
	line : int
		One-based source line, or zero for container/encoding errors.
	message : str
		Human-readable explanation.
	"""
	severity: Literal['error','warning','info']
	code: str
	line: int
	message: str


@dataclass(frozen=True)
class Node:
	"""One native source element with immutable children and exact bounds.

	Parameters
	----------
	kind : str
		Structural category; text and payload lines are also retained.
	name : str
		Native block, inset, directive or table-tag name.
	value : str
		Uninterpreted opening arguments or literal line content.
	start : int
		Inclusive character offset in decompressed source.
	end : int
		Exclusive character offset, including its original line ending.
	line : int
		One-based opening line.
	end_line : int
		One-based last included line.
	content_start : int
		Offset immediately after an opening marker.
	content_end : int
		Offset immediately before a closing marker, or source end if unclosed.
	closed : bool
		Whether a required closing marker was actually present.
	unknown : bool
		Whether this construct is outside the recognized structural vocabulary.
	children : tuple of Node
		Ordered nested elements, including whitespace and payload lines.
	"""
	kind: str
	name: str
	value: str
	start: int
	end: int
	line: int
	end_line: int
	content_start: int
	content_end: int
	closed: bool = True
	unknown: bool = False
	children: tuple[Node,...] = ()

	def walk(self) -> Iterator[Node]:
		"""Yield this node and its descendants in source order without recursion.

		Yields
		------
		Node
			Next source element in preorder.
		"""
		pending=[self]
		while pending:
			node=pending.pop()
			yield node
			pending.extend(reversed(node.children))


@dataclass(frozen=True)
class Property:
	"""A header property with its original value and source location.

	Parameters
	----------
	name : str
		Directive name without a backslash.
	value : str
		Literal, unexpanded property value.
	line : int
		One-based source line.
	"""
	name: str
	value: str
	line: int


@dataclass(frozen=True)
class Metadata:
	"""Native header information, independent of style interpretation.

	Parameters
	----------
	format : int or None
		Native document format counter, separate from application/layout versions.
	properties : tuple of Property
		Ordered direct header properties, retaining duplicates and unknown keys.
	modules : tuple of str
		Declared module names in original order.
	preamble : str
		Literal preamble block content.
	local_layout : str
		Literal local-layout block content.
	"""
	format: int | None
	properties: tuple[Property,...]
	modules: tuple[str,...]
	preamble: str
	local_layout: str

	def values(self, name: str) -> tuple[str,...]:
		"""Return every original value for a header property.

		Parameters
		----------
		name : str
			Unprefixed property name.

		Returns
		-------
		tuple of str
			Values in file order, without escape interpretation.
		"""
		return tuple(item.value for item in self.properties if item.name==name)


@dataclass(frozen=True)
class LyXDocument:
	"""A read-only inspection result retaining the complete input.

	Parameters
	----------
	original_bytes : bytes
		Exact input, including compression and any BOM.
	text : str
		Decoded, decompressed source with original whitespace and line endings.
	encoding : str
		Actual decoder used; invalid UTF-8 is retained with surrogate escapes.
	compressed : bool
		Whether input was gzip-compressed.
	root : Node
		Complete structural tree.
	metadata : Metadata
		Native header information.
	diagnostics : tuple of Diagnostic
		Ordered findings; no conversion or repair is performed.
	"""
	original_bytes: bytes
	text: str
	encoding: str
	compressed: bool
	root: Node
	metadata: Metadata
	diagnostics: tuple[Diagnostic,...]

	@property
	def valid(self) -> bool:
		"""Report whether parsing produced a usable LyX document.

		Returns
		-------
		bool
			Whether parsing produced a usable LyX document.
		"""
		return not any(item.severity=='error' for item in self.diagnostics)

	def raw(self, node: Node) -> str:
		"""Return an element's exact source, including its delimiters.

		Parameters
		----------
		node : Node
			Element belonging to this document.

		Returns
		-------
		str
			Unmodified source slice.
		"""
		return self.text[node.start:node.end]
