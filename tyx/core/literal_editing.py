"""Fast index shifts for edits within stable quoted and raw literals."""
from __future__ import annotations
from dataclasses import replace
from tyx.core.syntax import Index
from tyx.core.source_types import Span
from tyx.core.lexing import opaque_end
from tyx.core.incremental import shift_index


def literal_index(index: Index, source: str, start: int, end: int, value: str, owner: Span) -> Index | None:
	"""Shift opaque content without reparsing its enclosing code expression.

	Parameters
	----------
	index : Index
		Previous syntax metadata.
	source : str
		Current source after the edit.
	start : int
		Old edit start.
	end : int
		Old exclusive edit end.
	value : str
		Inserted characters.
	owner : Span
		Existing raw token or enclosing code expression.

	Returns
	-------
	Index or None
		Updated metadata, or no result for a delimiter or nonliteral edit.
	"""
	before=index.source;literal=None
	if owner.kind in ('raw_inline','raw_block'):
		if '`' in value or '`' in before[start:end]:return None
		literal=owner
	elif owner.kind=='command':
		if any(char in value or char in before[start:end] for char in ('"','\\')):return None
		position=owner.start+1
		while position<start:
			# Quotes inside content blocks are markup, not code strings.
			if before[position]=='[':return None
			stop=opaque_end(before,position)
			if before[position]=='"' and position<start and end<=stop and (start<stop or stop==len(before)):
				literal=Span(position,stop,'string');break
			position=stop if stop>position else position+1
	if literal is None:return None
	delta=len(value)-(end-start)
	if opaque_end(source,literal.start)!=literal.end+delta:return None
	moved=shift_index(index,source,start,end,value,prose_start=False)
	# Insertion at an unterminated literal's EOF expands its enclosing records.
	if end==len(before):
		for name in ('commands','declarations','raw','comments'):
			setattr(moved,name,[replace(updated,end=old.end+delta) if old.start<start and old.end==end else updated for old,updated in zip(getattr(index,name),getattr(moved,name))])
	return moved
