"""Conservative lexical indexing, without normalizing the user's Typst source.

This is deliberately not a Typst evaluator. Complex code expressions are
opaque; unsupported constructs remain visible and editable in the writing
view.
"""
from __future__ import annotations
from typing import Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.commands import CustomCommand
	from tyx.core.figures import Figure
	from tyx.core.lists import ListItem


from collections import Counter
from dataclasses import dataclass
import re
from tyx.core.parse_cache import boundaries
from tyx.core.code_boundaries import expression_end
from tyx.core.source_types import Span, Target
from tyx.core.lexing import LABEL, REF, IDENT, URL, PARBREAK, valid_label_name, raw_end, comment_end, opaque_end, math_end, balanced_end, statement_end, for_loop_end


HEADING = re.compile(r"=+[ \t]+([^\r\n]+)")
TABLE_FIGURE = re.compile(r"#figure\(\s*table\s*\(")


def duplicate_names(names: Iterable[str]) -> list[str]:
	"""Find repeated labels in one pass, shared by document/project diagnostics.

	Parameters
	----------
	names : iterable of str
		Names whose repeated occurrences are counted.

	Returns
	-------
	list of str
		Repeated names, sorted without duplicate entries.
	"""
	return sorted(name for name, count in Counter(names).items() if count > 1)


class Index:
	"""Index literal top-level elements and lexical label/reference occurrences.

	Parameters
	----------
	source : str
		Unmodified Typst document text.
	inline_commands : iterable of str, optional
		Configured command names recognized as argument/body components.
	code : bool, optional
		Scan a code fragment, such as an argument list, rather than markup.

	Notes
	-----
	Literal labels and references are indexed recursively. The component list
	contains outermost equations and caption-bearing figures; figure fields get
	their own indexes when opened. Generated content cannot be inferred.
	"""

	emphasis_toggle=True

	def __init__(self, source: str, inline_commands: Iterable[str]=(), *, code: bool=False) -> None:
		"""Initialize the index.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		inline_commands : Iterable[str], optional
			Inline commands used by this operation.
		code : bool, optional
			Source code to inspect, translate or render.
		"""
		self._styled_runs: tuple[str,tuple[tuple[int,int,str],...]] | None=None
		self.source = source
		self.inline_commands = frozenset(inline_commands)
		self.equations: list[Span] = []
		self.all_equations: list[Span] = []
		self.targets: list[Target] = []
		self.labels: list[Span] = []
		self.references: list[Span] = []
		self.headings: list[Span] = []
		self.heading_info: dict[int,tuple[int,str]] = {}
		self.declarations: list[Span] = []
		comments: set[Span] = set()
		self.commands: list[Span] = []
		self.figures: list[Figure] = []
		self.custom_commands: list[CustomCommand] = []
		self.components: list[Span] = []
		self.list_items: list[ListItem] = []
		self._prose_ranges: list[list[int]] = []
		self.raw: list[Span] = []
		self.formatting: list[Span] = []
		self.spell_suppressed = 0
		token = boundaries.set((source, {}, comments))
		try:
			self._scan_code(0, len(source)) if code else self._scan(0, len(source), True)
		finally:
			boundaries.reset(token)
		self.prose_ranges: list[Span] = [Span(a, b, 'prose') for a, b in self._prose_ranges]
		del self._prose_ranges
		self.comments: list[Span] = sorted(comments, key=lambda span:span.start)
		self.raw = sorted(set(self.raw), key=lambda span:span.start)
		self.targets.sort(key=lambda item: item.span.start)
		# Fold outermost components, including ones inside ordinary command
		# content blocks. Opening a figure gives its fields their own index.
		self.components = []
		end = 0
		for span in sorted([figure.span for figure in self.figures] + [command.span for command in self.custom_commands] + self.all_equations, key=lambda item: (item.start, -item.end)):
			if span.start >= end:
				self.components.append(span)
				end = span.end

	def _raw_span(self, start: int, end: int) -> None:
		"""Recognize a raw-text span beginning at the requested source offset.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.
		"""
		count = 0
		while start+count < len(self.source) and self.source[start+count] == '`': count += 1
		kind = 'raw_block' if count >= 3 and '\n' in self.source[start:end] else 'raw_inline'
		self.raw.append(Span(start, end, kind))

	def _scan(self, start: int, stop: int, top: bool) -> None:
		"""Index syntax, components and navigation targets in the source.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		stop : int
			Stop used by this operation.
		top : bool
			Whether this scan may produce top-level components.
		"""
		s, i = self.source, start
		markers: list[tuple[str, int]] = []
		while i < stop:
			if s[i] == 'h' and (url := URL.match(s, i)):
				i = url.end()
				continue
			# Double quotes are ordinary punctuation in markup; only code/math
			# strings are opaque. Code expressions below handle their own strings.
			end: int | None = opaque_end(s, i) if s[i] != '"' else i
			if end is not None and end != i:
				if s[i] == "`": self._raw_span(i, min(end,stop))
				i = end
				continue
			if s[i] in '*_':
				marker=s[i];before=s[i-1] if i>start else '';after=s[i+1] if i+1<stop else ''
				closes=bool(before) and not before.isspace() and not after.isalnum()
				opens=bool(after) and not after.isspace() and not before.isalnum()
				if markers and markers[-1][0]==marker and closes:
					_,first=markers.pop()
					self.formatting.append(Span(first,i+1,'strong' if marker=='*' else 'emph'))
				elif opens:markers.append((marker,i))
			if markers and s[i]=='\n' and PARBREAK.match(s,i,stop):markers.clear()
			if s[i] in '-+/0123456789':
				from tyx.core.lists import list_item
				item = list_item(s,i,start,stop)
				if item is not None: self.list_items.append(item)
			if s[i] == "#":
				i = self._scan_command(i, stop, top)
				continue
			if s[i] == "$":
				closed=math_end(s,i,stop)
				if closed is not None:
					j=closed-1
					self._scan_code(i + 1, j, references=False)
					span = Span(i, j + 1, "equation")
					self.all_equations.append(span)
					self._target(span)
					if top:
						self.equations.append(span)
						self.components.append(span)
					i = j + 1
					continue
			if s[i] == "<" and (match := LABEL.match(s, i)):
				self.labels.append(Span(i, match.end(), "label", match[1]))
				i = match.end()
				continue
			if s[i] == "@" and (match := REF.match(s, i)):
				self.references.append(Span(i, match.end(), "reference", match[1]))
				i = match.end()
				continue
			if top and s[i] == "=" and (i == 0 or s[i - 1] == "\n"):
				match = HEADING.match(s,i)
				if match:
					span = Span(i, match.end(), "heading", match[1])
					self.headings.append(span)
					self._target(span)
			if s[i] == "$":
				# An incomplete math edit remains math through the fragment end.
				i = stop
				continue
			if not self.spell_suppressed:
				if self._prose_ranges and self._prose_ranges[-1][1]==i:
					self._prose_ranges[-1][1]=i+1
				else:self._prose_ranges.append([i,i+1])
			i += 1

	def _scan_command(self, i: int, stop: int, top: bool) -> int:
		"""Index one hash expression and return its first unconsumed offset.

		Parameters
		----------
		i : int
			Offset of the hash introducing the expression.
		stop : int
			Exclusive end of the enclosing scan range.
		top : bool
			Whether top-level components and declarations should be recorded.

		Returns
		-------
		int
			Offset at which the enclosing scanner should resume.
		"""
		s = self.source
		match = IDENT.match(s, i + 1)
		name = match.group() if match else ""
		if match is not None and name in ('for','if','while','context','not'):
			end = expression_end(s,i+1)
			if end is not None and end <= stop:
				self.commands.append(Span(i, end, 'command'))
				self._scan_code(match.end(), end)
				i = end
				return i
		if name in self.inline_commands:
			from tyx.core.commands import command_at
			command = command_at(s, i, self.inline_commands)
			if command is not None and command.span.end <= stop:
				self.custom_commands.append(command)
				self.commands.append(Span(i, command.body.start-1, "command"))
				self._scan_code(command.arguments.start, command.arguments.end)
				self._scan(command.body.start, command.body.end, False)
				if command.label:
					self.labels.append(command.label)
				i = command.span.end
				return i
		if name == "figure":
			from tyx.core.figures import figure_at, is_table_body
			figure = figure_at(s, i)
			if figure is not None and figure.span.end <= stop:
				self.figures.append(figure)
				if top:
					self.components.append(figure.span)
				kind = "table" if is_table_body(s[figure.body.start:figure.body.end]) else "figure"
				self.targets.append(Target(Span(figure.span.start, figure.span.end, kind), figure.label, kind.title() + ": " + " ".join(s[figure.caption.start:figure.caption.end].split())[:80]))
				self.commands.append(Span(i, figure.body.start - 1, "command"))
				self._scan(figure.caption.start, figure.caption.end, False)
				for part in figure.argument_parts:
					self._scan_code(part.start,part.end)
				self._scan(figure.body.start, figure.body.end, False)
				if figure.label:
					self.labels.append(figure.label)
				i = figure.span.end
				return i
		if name in ("let", "import", "include", "set", "show", "return"):
			end = statement_end(s, i)
			self.commands.append(Span(i, end, "command"))
			if top and name in ("let", "import", "set"):
				self.declarations.append(Span(i, end, name))
			self._scan_code(i + 1, end)
			i = max(i + 1, end)
			return i
		j = match.end() if match else i + 1
		if not match and j<stop and s[j] not in '([{':
			j=expression_end(s,j)
		command_end = j
		while j < stop:
			if s[j]=='.' and (field:=IDENT.match(s,j+1)):
				j=command_end=field.end()
				continue
			if s[j] not in '([{':break
			from tyx.core.lexing import group_end
			end = group_end(s,j) or stop
			if s[j] != "[":
				command_end = end
			if s[j] == "[":
				if name in ('strong','emph'):self.formatting.append(Span(j+1,end-1,name))
				self._scan(j + 1, end - 1, False)
			else:
				self._scan_code(j + 1, end - 1, content_style=name if name in ('strong','emph') else None)
			j = end
		self.commands.append(Span(i, command_end, "command"))
		if top and name in ("figure", "table", "math.equation"):
			span = Span(i, j, 'equation' if name=='math.equation' else "table" if name == "table" or TABLE_FIGURE.match(s,i,j) else "figure")
			self._target(span)
		i = max(i + 1, j)
		return i

	def _scan_code(self, start: int, stop: int, references: bool=True, content_style: str | None=None) -> None:
		"""Scan a Typst code region while respecting protected literals.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		stop : int
			Stop used by this operation.
		references : bool, optional
			Whether to enable references for this operation.
		content_style : str | None, optional
			Content style used by this operation.
		"""
		self.spell_suppressed+=1
		try:self._scan_code_inner(start,stop,references,content_style)
		finally:self.spell_suppressed-=1

	def _scan_code_inner(self, start: int, stop: int, references: bool=True, content_style: str | None=None) -> None:
		"""Find content blocks within argument lists without reading code strings.

		Parameters
		----------
		start : int
			Inclusive Python character offset where scanning or editing begins.
		stop : int
			Exclusive upper bound of the source scope being scanned.
		references : bool, optional
			Index label references and markup content inside the code scope.
			Defaults to ``True``.
		content_style : str, optional
			Markup style inherited by content arguments, such as ``strong`` or
			``emph``.
		"""
		from tyx.core.lexing import group_end
		i, source = start, self.source
		while i < stop:
			end: int | None = opaque_end(source, i)
			if end is not None and end != i:
				if source[i] == "`": self._raw_span(i, min(end,stop))
				i = end
			elif references and source[i]=='$':
				closed=math_end(source,i,stop)
				if closed is None:i=stop;continue
				self._scan_code(i+1,closed-1,references=False)
				span=Span(i,closed,'equation')
				self.all_equations.append(span);self._target(span)
				i=closed
			elif source[i] in 'fiwc' and (i == start or not (source[i-1].isalnum() or source[i-1] in '_.-')) and (match := IDENT.match(source, i)) and match.group() in ('for','if','while','context'):
				end = expression_end(source,i)
				if end is not None and end <= stop:
					self.commands.append(Span(i, end, 'command'))
				i = match.end()
			elif source[i] == "#":
				match = IDENT.match(source, i + 1)
				end = match.end() if match else i + 1
				end=min(expression_end(source,i+1),stop)
				self.commands.append(Span(i, end, "command"))
				i = match.end() if match else i + 1
			elif source[i] in "([{":
				end = group_end(source, i)
				closed = end is not None and end <= stop
				inner_end = end-1 if end is not None and end <= stop else stop
				if source[i] == "[" and (references or i>start and source[i-1]=="#"):
					if content_style:self.formatting.append(Span(i+1,inner_end,content_style))
					self._scan(i + 1, inner_end, False)
				else:
					self._scan_code(i + 1, inner_end, references)
				i = end if end is not None and end <= stop else stop
			elif references and source[i] == "<" and (match := LABEL.match(source, i)):
				self.references.append(Span(i, match.end(), "label_reference", match[1]))
				i = match.end()
			else:
				i += 1

	def _target(self, span: Span) -> None:
		"""Record a label or reference as a navigation target.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		j = span.end
		while j < len(self.source) and self.source[j].isspace():
			j += 1
		match = LABEL.match(self.source, j)
		label = Span(j, match.end(), "label", match[1]) if match else None
		if span.kind == "heading":
			# Heading labels commonly appear on the heading line.
			inline = LABEL.search(self.source, span.start, span.end)
			if inline:
				label = Span(inline.start(), inline.end(), "label", inline[1])
		description = " ".join(self.source[span.start:span.end].split())[:100]
		self.targets.append(Target(span, label, description))

	def context_before(self, offset: int) -> str:
		"""Return supported declarations, excluding document layout settings.

		Parameters
		----------
		offset : int
			Python character offset in the original source.

		Returns
		-------
		str
			Supported declarations before the requested offset, excluding
			layout-only settings.
		"""
		parts = []
		for span in self.declarations:
			if span.end > offset:
				continue
			text = self.source[span.start:span.end]
			if span.kind != "set" or re.match(r"#set\s+(text|math\.[\w-]+)\s*\(", text):
				parts.append(text)
		return "\n".join(parts)

	@property
	def problems(self) -> tuple[list[str], list[str]]:
		"""Report malformed source constructs recognized by the syntax index.

		Returns
		-------
		tuple[list[str], list[str]]
			Collected values in the order and structure defined by this
			operation.
		"""
		names = [label.name for label in self.labels]
		duplicates = duplicate_names(names)
		missing = sorted({ref.name for ref in self.references} - set(names))
		return duplicates, missing


__all__ = ['IDENT', 'Index', 'LABEL', 'PARBREAK', 'REF', 'Span', 'Target', 'URL', 'balanced_end', 'boundaries', 'comment_end', 'duplicate_names', 'for_loop_end', 'opaque_end', 'raw_end', 'statement_end', 'valid_label_name']
