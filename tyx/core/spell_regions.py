"""Track changed words and prose eligibility between spelling passes.

Changed-word ranges and changes in prose eligibility between spelling
passes.
"""
from __future__ import annotations
from typing import Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.core.syntax


def merge_ranges(ranges: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
	result: list[tuple[int, int]] = []
	for a, b in sorted(ranges):
		if a > b: continue
		if result and a <= result[-1][1]: result[-1] = result[-1][0], max(b, result[-1][1])
		else: result.append((a, b))
	return result


def move_ranges(ranges: list[tuple[int, int]], start: int, end: int, value: str) -> list[tuple[int, int]]:
	delta = len(value)-(end-start)
	def left(x: int) -> int: return x if x <= start else x+delta if x >= end else start
	def right(x: int) -> int: return x if x < start else x+delta if x >= end else start+len(value)
	return merge_ranges((left(a), right(b)) for a, b in ranges)


def lines_covering(source: str, ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
	result = []
	for a, b in ranges:
		a = max(0, min(a, len(source)))
		b = max(a, min(b, len(source)))
		first = source.rfind('\n', 0, a)+1
		last = source.find('\n', b-1 if b > a else b)
		result.append((first, len(source) if last < 0 else last+1))
	return merge_ranges(result)


def words_covering(source: str, ranges: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
	"""Expand ranges through intersected words, leaving boundary neighbors alone.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	ranges : iterable of (int, int)
		Half-open source intervals to expand to complete word boundaries.

	Returns
	-------
	list of (int, int)
		Merged source intervals expanded to intersecting word boundaries.
	"""
	def letter(position: int) -> bool:return source[position].isalnum() or source[position] in "_'’"
	result=[]
	for start,end in ranges:
		start=max(0,min(start,len(source)));end=max(start,min(end,len(source)))
		if start<len(source) and letter(start):
			while start>0 and letter(start-1):start-=1
		if end>0 and letter(end-1):
			while end<len(source) and letter(end):end+=1
		result.append((start,end))
	return merge_ranges(result)


def edited_words(before: str,after: str,start: int,end: int,value: str) -> list[tuple[int, int]]:
	"""Invalidate changed words, split/join fragments and changed URL eligibility.

	Old word boundaries matter when a space splits an existing word. New ones
	matter when deleting a separator joins words. Neither case requires storing
	a second copy of every checked word or revisiting the rest of its line.

	Parameters
	----------
	before : str
		Original source before the edit.
	after : str
		Source after the edit.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	end : int
		Exclusive Python character offset where the source range ends.
	value : str
		Input value to decode or validate.

	Returns
	-------
	list of (int, int)
		Word intervals invalidated in the updated source.
	"""
	ranges=move_ranges(words_covering(before,[(start,end)]),start,end,value)
	ranges.extend(words_covering(after,[(start,start+len(value))]))
	# URL/email exclusion can change for an entire whitespace-delimited token,
	# even if only punctuation or a prefix changed. Compare those exclusions
	# locally so ordinary punctuation does not recheck unchanged neighbors.
	from tyx.core.text_patterns import URL
	def urls(source: str,a: int,b: int) -> list[tuple[int, int]]:
		while a>0 and not source[a-1].isspace():a-=1
		while b<len(source) and not source[b].isspace():b+=1
		return [(match.start(),match.end()) for match in URL.finditer(source,a,b)]
	old=move_ranges(urls(before,start,end),start,end,value)
	new=urls(after,start,start+len(value))
	ranges.extend(eligibility_changes(old,new))
	return words_covering(after,ranges)


def eligibility_changes(before: Iterable[tuple[int, int]], after: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
	"""Return intervals that entered or left prose, using a linear event sweep.

	Parameters
	----------
	before : iterable of (int, int)
		Scanner-confirmed prose intervals before the edit.
	after : iterable of (int, int)
		Scanner-confirmed prose intervals after the edit.

	Returns
	-------
	list of (int, int)
		Merged intervals that entered or left scanner-confirmed prose.
	"""
	events: list[tuple[int, int]] = []
	for bit, ranges in ((1, before), (2, after)):
		for a, b in ranges:
			if a < b: events.extend(((a, bit), (b, bit)))
	state, previous = 0, 0
	result: list[tuple[int, int]] = []
	for position, bit in sorted(events):
		if state in (1, 2) and previous < position: result.append((previous, position))
		state ^= bit
		previous = position
	return merge_ranges(result)


def intersect_prose(prose: list[tyx.core.syntax.Span], ranges: list[tuple[int, int]]) -> list[tyx.core.syntax.Span]:
	from tyx.core.source_types import Span
	result = []
	i = 0
	for span in prose:
		while i < len(ranges) and ranges[i][1] <= span.start: i += 1
		j = i
		while j < len(ranges) and ranges[j][0] < span.end:
			a, b = max(span.start, ranges[j][0]), min(span.end, ranges[j][1])
			if a < b: result.append(Span(a, b, 'prose'))
			j += 1
	return result
