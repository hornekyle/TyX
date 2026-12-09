"""Immutable emphasis runs reusable by every view of a syntax snapshot."""
from __future__ import annotations
from collections import defaultdict
from typing import Iterator, TYPE_CHECKING
if TYPE_CHECKING:
	from tyx.core.syntax import Index


def compose_runs(index: Index) -> Iterator[tuple[int, int, str]]:
	"""Compose bold and italic ranges in a single sweep.

	Parameters
	----------
	index : Index
		Syntax index for the corresponding, unmodified source.

	Yields
	------
	tuple of (int, int, str)
		Source start, exclusive end and combined font-style tag.
	"""
	events=defaultdict(list)
	def add(start: int,end: int,kind: str) -> None:
		"""Add the compose runs.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.
		kind : str
			Category identifying the source construct or requested operation.
		"""
		if start<end:events[start].append((kind,1));events[end].append((kind,-1))
	for span in index.formatting:add(span.start,span.end,span.kind)
	if not events:return
	for span in index.headings:add(span.start,span.end,'heading')
	for item in index.list_items:
		if item.term:add(item.term.start,item.term.end+1,'term')
	active: defaultdict[str, int] = defaultdict(int)
	previous=0
	for offset,changes in sorted(events.items()):
		italic=active['emph']%2 if index.emphasis_toggle else int(active['emph']>0)
		if previous<offset and (active['strong'] or italic):
			base='heading' if active['heading'] else 'strong' if active['term'] else 'text'
			yield previous,offset,f'markup_{base}_{int(active["strong"]>0)}_{italic}'
		for kind,delta in changes:active[kind]+=delta
		previous=offset



def styled_runs(index: Index) -> Iterator[tuple[int,int,str]]:
	"""Resolve overlapping formatting spans into nonoverlapping styled runs.

	Parameters
	----------
	index : Index
		Index identifying the requested item or source position.

	Returns
	-------
	Iterator[tuple[int, int, str]]
		Source ranges and values describing the matching or formatted
		content.
	"""
	cache=index._styled_runs
	if cache is None or cache[0] is not index.source:
		cache=index._styled_runs=(index.source,tuple(compose_runs(index)))
	return iter(cache[1])
