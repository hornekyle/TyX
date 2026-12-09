"""Separate reference targets from the document's heading outline."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.syntax import Index


from dataclasses import dataclass
import re

from tyx.core.source_types import Target


def reference_targets(index: Index) -> list[Target]:
	"""Return only labeled structural elements, never promote unlabeled content.

	Parameters
	----------
	index : Index
		Syntax index for the corresponding, unmodified source.

	Returns
	-------
	list of Target
		Labeled figures, tables, equations and headings in source order.
	"""
	return [target for target in index.targets if target.label is not None and target.kind in ("figure", "table", "equation", "heading")]


@dataclass(frozen=True)
class OutlineEntry:
	target: Target
	title: str
	level: int
	parent: int | None


HEADING_MARKER = re.compile(r"=+")


def outline_entries(index: Index) -> list[OutlineEntry]:
	"""Return headings in source order, linked to their nearest parent heading.

	Parameters
	----------
	index : Index
		Syntax index for the corresponding, unmodified source.

	Returns
	-------
	list of OutlineEntry
		Heading entries linked to their nearest parent heading.
	"""
	entries: list[OutlineEntry] = []
	stack: list[int] = []
	targets = {target.span.start: target for target in index.targets if target.kind == "heading"}
	for heading in index.headings:
		target = targets[heading.start]
		if heading.start in index.heading_info:
			level,title=index.heading_info[heading.start]
		else:
			marker = HEADING_MARKER.match(index.source,heading.start,heading.end)
			assert marker is not None
			level = len(marker.group())
			end = heading.end
			if target.label is not None and heading.start <= target.label.start < heading.end:end = target.label.start
			title = re.sub(r"^=+\s+", "", index.source[heading.start:end]).strip()
		while stack and entries[stack[-1]].level >= level:
			stack.pop()
		entries.append(OutlineEntry(target, title, level, stack[-1] if stack else None))
		stack.append(len(entries) - 1)
	return entries
