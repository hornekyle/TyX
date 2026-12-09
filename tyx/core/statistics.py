"""Literal document statistics, independent of presentation and dictionaries."""
from __future__ import annotations
from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
	from tyx.core.document import Document


from bisect import bisect_left, bisect_right
from collections import Counter
import re

class DocumentStatistics(TypedDict):
	words: int
	equations: int
	labels: int
	references: int
	figures: int
	tables: int
	inline_commands: dict[str, int]


WORD = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*", re.UNICODE)


def word_count(document: Document, start: int=0, end: int | None=None) -> int:
	"""Count prose words in a source range using the existing syntax index.

	Parameters
	----------
	document : Document
		Document supplying canonical source and its syntax index.
	start : int, optional
		Inclusive Python character offset where scanning or editing begins.
		Defaults to ``0``.
	end : int, optional
		Exclusive Python character offset where the source range ends.

	Returns
	-------
	int
		Number of prose words intersecting the requested source range.
	"""
	source = document.text
	end = len(source) if end is None else min(end, len(source))
	start = max(0, start)
	if start >= end:
		return 0
	prose = document.index.prose_ranges
	first = bisect_right(prose, start, key=lambda span: span.end)
	count = 0
	for i in range(first, len(prose)):
		span = prose[i]
		if span.start >= end:
			break
		count += sum(1 for _ in WORD.finditer(source, max(start, span.start), min(end, span.end)))
	return count


def document_statistics(document: Document) -> DocumentStatistics:
	"""Count literal objects, treating figure-wrapped tables as tables.

	Parameters
	----------
	document : Document
		Document supplying canonical source and its syntax index.

	Returns
	-------
	DocumentStatistics
		Counts of prose words, literal objects, labels, references and
		configured commands.
	"""
	from tyx.core.lexing import IDENT
	from tyx.core.lexing import trivia_end
	index = document.index
	source = document.text
	calls = {}
	for span in index.commands:
		name = IDENT.match(source, span.start + 1)
		if name is None:
			continue
		end = trivia_end(source, name.end())
		if end < len(source) and source[end] in '([':
			calls[span.start] = name[0]
	tables = sorted(start for start, name in calls.items() if name == 'table')
	wrapped = {target.span.start: target.span for target in index.targets
		if target.kind == 'table' and calls.get(target.span.start) == 'figure'}
	# Navigation's target kind only recognizes a leading table. Inspect indexed
	# calls throughout each body, including after setup and inside layout blocks.
	# Use source ranges so captions, strings, comments and raw examples cannot
	# turn an ordinary figure into a table.
	for figure in index.figures:
		first = bisect_left(tables, figure.body.start)
		if first < len(tables) and tables[first] < figure.body.end:
			wrapped[figure.span.start] = figure.span
	implicit_tables = 0
	for span in wrapped.values():
		first = bisect_left(tables, span.start)
		implicit_tables += first == len(tables) or tables[first] >= span.end
	return dict(words=word_count(document), equations=len(index.all_equations),
		labels=len(index.labels), references=len(index.references),
		figures=sum(name == 'figure' for name in calls.values()) - len(wrapped),
		tables=len(tables) + implicit_tables,
		inline_commands=dict(sorted(Counter(command.name for command in index.custom_commands).items())))
