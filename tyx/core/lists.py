"""Source ranges for character-preserving decoration of Typst markup lists."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.source_types import Span


from dataclasses import dataclass
import re


LIST_MARKER = re.compile(r"(-|\+|[0-9]+\.|/)[ \t]+")


@dataclass(frozen=True)
class ListItem:
	marker: Span
	kind: str
	line_start: int
	content_start: int
	line_end: int
	indent: int
	scope: tuple[int, int]
	term: Span | None = None


def list_item(source: str, offset: int, start: int, stop: int) -> ListItem | None:
	"""Read a marker only at the beginning of a line in a markup scope.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	offset : int
		Python character offset in the original source.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	stop : int
		Exclusive upper bound of the source scope being scanned.

	Returns
	-------
	ListItem or None
		Recognized marker, content bounds and definition term, if present.
	"""
	from tyx.core.source_types import Span
	from tyx.core.lexing import opaque_end
	from tyx.core.lexing import group_end
	line = max(start,source.rfind('\n',start,offset)+1)
	prefix = source[line:offset]
	if prefix.strip(): return None
	match = LIST_MARKER.match(source,offset,stop)
	if not match: return None
	end = source.find('\n',offset,stop)
	end = stop if end<0 else end
	content = match.end()
	kind = 'bullet' if match[1]=='-' else 'definition' if match[1]=='/' else 'enum'
	term = None
	if kind=='definition':
		i = content
		while i<end:
			closed = opaque_end(source,i) if source[i]!='"' else i
			if closed!=i: i=closed
			elif source[i] in '[({': i=group_end(source,i) or end
			elif source[i]=='$':
				i += 1
				while i<end and source[i]!='$':
					closed = opaque_end(source,i)
					i = closed if closed!=i else i+1
				i += 1
			elif source[i]==':':
				if source[content:i].strip(): term=Span(content,i,'definition_term')
				break
			else: i+=1
		if term is None: return None
	return ListItem(Span(offset,offset+len(match[1]),'list_marker'),kind,line,content,end,
		len(prefix),(start,stop),term)

