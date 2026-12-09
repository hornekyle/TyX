"""Reparse a bounded code expression while retaining the surrounding index."""
from __future__ import annotations
from dataclasses import dataclass, replace
import re
from tyx.core.syntax import Index
from tyx.core.source_types import Span
from tyx.core.code_boundaries import expression_end
from tyx.core.incremental import shift_index
from tyx.core.lexing import opaque_end
from tyx.core.literal_editing import literal_index


@dataclass(frozen=True)
class CodeUpdate:
	"""A local index update and the display/context work it requires.

	Parameters
	----------
	index : Index
		Complete updated document index.
	region : Span
		New source range requiring local syntax styling.
	declarations_changed : bool
		Whether dependent previews need a deferred context refresh.
	"""
	index: Index
	region: Span
	declarations_changed: bool


def code_index(index: Index, source: str, start: int, end: int, value: str) -> CodeUpdate | None:
	"""Reparse one code expression when its outer and navigation boundaries hold.

	Parameters
	----------
	index : Index
		Previous complete syntax index.
	source : str
		Updated source.
	start : int
		Old edit start.
	end : int
		Old exclusive edit end.
	value : str
		Replacement text.

	Returns
	-------
	CodeUpdate or None
		Local update, or no result when a full parse/layout is necessary.
	"""
	before=index.source
	literals=[span for span in [*index.raw,*index.comments] if span.start<start and end<=span.end]
	owners=[span for span in index.commands if span.start<start and end<=span.end and before[span.start:span.start+1]=='#']
	if not literals and not owners:return None
	if any(re.match(r'#(?:include|import)\b',before[span.start:span.end]) for span in owners):return None
	owner=min(literals,key=lambda span:span.end-span.start) if literals else max(owners,key=lambda span:span.end-span.start)
	if not literals:
		owner=replace(owner,end=expression_end(before,owner.start+1))
	if any(span.start<owner.end and owner.start<span.end for span in [*index.components,*(item.span for item in index.targets)]):return None
	literal_update=literal_index(index,source,start,end,value,owner)
	if literal_update is not None:return CodeUpdate(literal_update,Span(owner.start,owner.end+len(value)-(end-start),'command'),any(span.start<=owner.start and owner.end<=span.end for span in index.declarations))
	delta=len(value)-(end-start)
	stop=owner.end+delta
	literal=owner.kind in ('raw_inline','raw_block','comment')
	boundary=opaque_end(source,owner.start) if literal else expression_end(source,owner.start+1)
	if boundary!=stop or not literal and source[owner.start:owner.start+1]!='#':return None
	fragment=source[owner.start:stop]
	local=Index(fragment,index.inline_commands)
	if not literal and not any(span.start==0 for span in local.commands):return None
	moved=shift_index(index,source,start,end,value,prose_start=False)
	if local.components or local.targets:return None
	if any(re.match(r'#(?:include|import)\b',fragment[span.start:span.end]) for span in local.commands):return None
	# Translate only the bounded fragment's records, without scanning a prefix.
	if owner.start:
		for name in ('equations','all_equations','labels','references','headings','declarations','comments','commands','prose_ranges','raw','formatting'):
			setattr(local,name,[replace(span,start=span.start+owner.start,end=span.end+owner.start) for span in getattr(local,name)])
		local.list_items=[replace(item,
			marker=replace(item.marker,start=item.marker.start+owner.start,end=item.marker.end+owner.start),
			term=replace(item.term,start=item.term.start+owner.start,end=item.term.end+owner.start) if item.term else None,
			line_start=item.line_start+owner.start,content_start=item.content_start+owner.start,
			line_end=item.line_end+owner.start,scope=(item.scope[0]+owner.start,item.scope[1]+owner.start)) for item in local.list_items]
	local.source=source
	def inside(span: Span) -> bool:
		"""Report whether an offset lies inside a protected code interval.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		bool
			Whether an offset lies inside a protected code interval.
		"""
		return owner.start<=span.start and span.end<=owner.end
	def splice(old: list[Span], shifted: list[Span], parsed: list[Span]) -> list[Span]:
		"""Replace a source interval while retaining the surrounding text.

		Parameters
		----------
		old : list[Span]
			Previous value to compare, replace or restore.
		shifted : list[Span]
			Shifted used by this operation.
		parsed : list[Span]
			Parsed used by this operation.

		Returns
		-------
		list[Span]
			Collected values in the order and structure defined by this
			operation.
		"""
		result: list[Span]=[]
		inserted=False
		for item,updated in zip(old,shifted):
			contained=inside(item)
			if not inserted and (contained or item.start>=owner.end):
				result.extend(parsed);inserted=True
			if not contained:
				result.append(replace(item,start=item.start+delta,end=item.end+delta) if item.start>=owner.end else updated)
		if not inserted:result.extend(parsed)
		return result

	# Navigation, folding and list/format ownership must retain their structure.
	# Otherwise a full pass updates the corresponding widgets and trees.
	for old,shifted,parsed in ((index.labels,moved.labels,local.labels),(index.references,moved.references,local.references),(index.formatting,moved.formatting,local.formatting)):
		if [updated for item,updated in zip(old,shifted) if inside(item)]!=parsed:return None
	if [updated for item,updated in zip(index.list_items,moved.list_items) if inside(item.marker)]!=local.list_items:return None
	for name in ('commands','comments','raw','declarations','prose_ranges'):
		setattr(moved,name,splice(getattr(index,name),getattr(moved,name),getattr(local,name)))
	# Adjacent prose spans are coalesced by the full scanner.
	merged: list[Span]=[]
	for span in moved.prose_ranges:
		if merged and merged[-1].end==span.start:merged[-1]=replace(merged[-1],end=span.end)
		else:merged.append(span)
	moved.prose_ranges=merged
	return CodeUpdate(moved,Span(owner.start,stop,'command'),any(span.start<=owner.start and owner.end<=span.end for span in index.declarations))
