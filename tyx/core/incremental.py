"""Conservative source-index updates for edits that cannot alter Typst syntax."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.syntax import Index


from copy import copy
from dataclasses import replace
from tyx.core.source_types import Target
from tyx.core.figures import Figure
from tyx.core.commands import CustomCommand
from tyx.core.lists import ListItem
import re

from tyx.core.source_types import Span


PLAIN = re.compile(r"(?:[^\W_]|[ \t.,!?'’\"…])*", re.UNICODE)


def prose_index(index: Index, source: str, start: int, end: int, value: str) -> Index | None:
	"""Shift ranges for ordinary prose edits and safe line splits, or decline.

	Any syntax punctuation, boundary ambiguity, code, component definition,
	heading, list marker or definition term takes the ordinary parser path.

	Parameters
	----------
	index : Index
		Syntax index for the corresponding, unmodified source.
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	end : int
		Exclusive Python character offset where the source range ends.
	value : str
		Input value to decode or validate.

	Returns
	-------
	Index or None
		Shifted syntax index, or no index when a full parse is required.
	"""
	before = index.source
	if any(span.start<start<span.end or span.end==start and (end>start or value and value!='\n') for span in index.comments):return None
	if any(span.start<start<span.end or span.end==start and (end>start or value and not value[0].isspace()) for span in index.commands):return None
	removed = before[start:end]
	linebreak=value=='\n' and start==end
	if not (linebreak or PLAIN.fullmatch(value)) or not PLAIN.fullmatch(removed) or '\n' in removed:
		return None
	if any(char in "#$[]{}()<>@`\\/_*:=+-" for char in before[max(0, start-1):start]+before[end:end+1]):
		return None
	line = before.rfind('\n', 0, start)+1
	if re.search(r'@[\w.:\-]*$',before[line:start]):return None
	stop = before.find('\n', end)
	stop = len(before) if stop < 0 else stop
	old_line = before[line:stop]
	new_line = before[line:start]+value+before[end:stop]
	definition_split=linebreak and any(item.term and item.line_start<=start<=item.line_end and start>item.term.end+2 for item in index.list_items)
	for candidate in (old_line,new_line):
		if candidate.lstrip().startswith(('=', '#', '`')) or candidate.lstrip().startswith('/') and not definition_split:
			return None
	if linebreak and (re.match(r'(?:[-+/=#`]|\d+\.)',before[start:stop].lstrip()) or any(span.start<start<span.end for span in index.formatting)):
		return None
	if not linebreak and not old_line[:start-line].strip() and (not value or value.isspace() or removed.isspace()):
		return None
	if not any(span.start <= start and end <= span.end for span in index.prose_ranges):
		return None
	if any(span.start <= start < span.end or span.start < end <= span.end for span in [*index.components, *(target.span for target in index.targets)]):
		return None
	if any(span.start <= start <= span.end for span in index.headings):
		return None
	for item in index.list_items:
		if item.line_start <= start <= item.line_end:
			if start <= item.content_start or item.term and start <= item.term.end:
				return None
	# A removed prefix must not expose a new marker (e.g. "a1. item" -> "1. item").
	if re.match(r'(?:[-+/=]|\d+\.)\s', new_line.lstrip()) and not re.match(r'(?:[-+/=]|\d+\.)\s', old_line.lstrip()):
		return None
	return shift_index(index,source,start,end,value)


def shift_index(index: Index, source: str, start: int, end: int, value: str, *, prose_start: bool=True) -> Index:
	"""Move index records across an edit whose local syntax is handled separately.

	Parameters
	----------
	index : Index
		Index before the edit.
	source : str
		Updated source.
	start : int
		Edit start in the old source.
	end : int
		Old exclusive edit end.
	value : str
		Replacement text.
	prose_start : bool, optional
		Include insertions at the start of a prose/formatting span in that span.

	Returns
	-------
	Index
		Copy with shifted source records; unchanged records remain shared.
	"""
	linebreak=value=='\n' and start==end

	delta = len(value)-(end-start)
	def position(offset: int) -> int:
		"""Return the position for the shift index.

		Parameters
		----------
		offset : int
			Python character offset in the source text.

		Returns
		-------
		int
			The position for the shift index.
		"""
		return offset+delta if offset >= end else offset
	def shift_span(item: Span) -> Span:
		"""Shift span source positions after an edit.

		Parameters
		----------
		item : Span
			Individual value or widget item being processed.

		Returns
		-------
		Span
			Value produced by the requested operation.
		"""
		if item.start<=start and end<=item.end and (item.kind in ('prose','strong','emph') and (item.start<start or prose_start) or item.start<start and end<item.end):
			return replace(item, end=item.end+delta)
		if item.start >= end:
			return replace(item, start=item.start+delta, end=item.end+delta)
		return item

	def shift_optional(item: Span | None) -> Span | None:
		"""Shift optional source positions after an edit.

		Parameters
		----------
		item : Span | None
			Individual value or widget item being processed.

		Returns
		-------
		Span | None
			Result of the operation, or None when no value is available.
		"""
		return shift_span(item) if item is not None else None

	def shift_target(item: Target) -> Target:
		"""Shift target source positions after an edit.

		Parameters
		----------
		item : Target
			Individual value or widget item being processed.

		Returns
		-------
		Target
			Value produced by the requested operation.
		"""
		return replace(item, span=shift_span(item.span), label=shift_optional(item.label))

	def shift_figure(item: Figure) -> Figure:
		"""Shift figure source positions after an edit.

		Parameters
		----------
		item : Figure
			Individual value or widget item being processed.

		Returns
		-------
		Figure
			Value produced by the requested operation.
		"""
		return replace(item, span=shift_span(item.span), caption=shift_span(item.caption),
			body=shift_span(item.body), label=shift_optional(item.label),
			arguments=shift_span(item.arguments), caption_argument=shift_span(item.caption_argument),
			argument_parts=tuple(shift_span(part) for part in item.argument_parts))

	def shift_command(item: CustomCommand) -> CustomCommand:
		"""Shift command source positions after an edit.

		Parameters
		----------
		item : CustomCommand
			Individual value or widget item being processed.

		Returns
		-------
		CustomCommand
			Value produced by the requested operation.
		"""
		return replace(item, span=shift_span(item.span), arguments=shift_span(item.arguments),
			argument_group=shift_optional(item.argument_group), body=shift_span(item.body),
			label=shift_optional(item.label))

	def shift_list(item: ListItem) -> ListItem:
		"""Shift list source positions after an edit.

		Parameters
		----------
		item : ListItem
			Individual value or widget item being processed.

		Returns
		-------
		ListItem
			Value produced by the requested operation.
		"""
		line_start=item.line_start if item.line_start<=start else position(item.line_start)
		line_end=source.find('\n',line_start)
		return replace(item, marker=shift_span(item.marker), term=shift_optional(item.term),
			line_start=item.line_start if item.line_start <= start else position(item.line_start),
			content_start=item.content_start if item.content_start <= start else position(item.content_start),
			line_end=len(source) if line_end<0 else min(line_end,position(item.scope[1])),
			scope=(item.scope[0] if item.scope[0] <= start else position(item.scope[0]), position(item.scope[1])))

	result = copy(index)
	result._styled_runs=None
	result.equations = [shift_span(item) for item in index.equations]
	result.all_equations = [shift_span(item) for item in index.all_equations]
	result.labels = [shift_span(item) for item in index.labels]
	result.references = [shift_span(item) for item in index.references]
	result.headings = [shift_span(item) for item in index.headings]
	result.declarations = [shift_span(item) for item in index.declarations]
	result.comments = [shift_span(item) for item in index.comments]
	result.commands = [shift_span(item) for item in index.commands]
	result.components = [shift_span(item) for item in index.components]
	result.prose_ranges = [shift_span(item) for item in index.prose_ranges]
	result.raw = [shift_span(item) for item in index.raw]
	result.formatting = [shift_span(item) for item in index.formatting]
	result.targets = [shift_target(item) for item in index.targets]
	result.figures = [shift_figure(item) for item in index.figures]
	result.custom_commands = [shift_command(item) for item in index.custom_commands]
	result.list_items = [shift_list(item) for item in index.list_items]
	result.source = source
	return result
