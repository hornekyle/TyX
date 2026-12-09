"""Natural-language tokens extracted from scanner-confirmed source prose."""
from __future__ import annotations
from typing import Iterator, TYPE_CHECKING
import re
from tyx.core.text_patterns import WORD, URL
if TYPE_CHECKING:
	from tyx.core.syntax import Index


def prose_words(source: str,index: Index) -> Iterator[tuple[int, int, str]]:
	"""Find natural-language words only in scanner-confirmed markup prose.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	index : Index
		Syntax index whose prose ranges determine spelling eligibility.

	Yields
	------
	tuple of (int, int, str)
		Word start, exclusive end and literal token in the source.
	"""
	excluded=[(match.start(),match.end()) for match in URL.finditer(source)]
	# Merge exclusions once; a binary search replaces a full scan per word.
	from tyx.core.spell_regions import merge_ranges
	from bisect import bisect_right
	excluded=merge_ranges(excluded)
	starts=[a for a,b in excluded]
	for span in index.prose_ranges:
		for match in WORD.finditer(source,span.start,span.end):
			position=bisect_right(starts,match.start())-1
			if position>=0 and match.start()<excluded[position][1]:continue
			if match.start()>span.start and (source[match.start()-1].isdigit() or source[match.start()-1]=='_'):continue
			if match.end()<span.end and (source[match.end()].isdigit() or source[match.end()]=='_'):continue
			yield match.start(),match.end(),match[0]

