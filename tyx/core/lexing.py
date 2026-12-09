"""Typst lexical primitives shared by structural recognizers."""
from __future__ import annotations
import re

from tyx.core.source_types import Span
from tyx.core.parse_cache import boundaries, cached_boundary

STRING_EDGE = re.compile(r'["\\]')

LABEL = re.compile(r"<([^<>\s]+)>")

REF = re.compile(r"@([\w](?:[\w.:\-]*[\w:\-])?)", re.UNICODE)

IDENT = re.compile(r"[\w-]+(?:\.[\w-]+)*")

URL = re.compile(r"https?://[^\s<>\[\]{}]+")

PARBREAK = re.compile(r'\n[ \t]*\n')

def valid_label_name(name: str) -> bool:
	"""Accept names that can be represented by both <label> and @label.

	Parameters
	----------
	name : str
		Literal label or command name, without its Typst delimiters.

	Returns
	-------
	bool
		Whether the name is valid for both a literal label and an
		@reference.
	"""
	return bool(LABEL.fullmatch(f"<{name}>") and REF.fullmatch(f"@{name}"))

def raw_end(source: str, start: int) -> int:
	"""Match an exact backtick run; two backticks denote empty inline raw.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Offset of the opening backtick run.

	Returns
	-------
	int
		Exclusive end of the raw token, or the source end for an open
		fence.
	"""
	end = start
	while end < len(source) and source[end] == '`': end += 1
	count = end-start
	if count == 2: return end
	fence = '`'*count
	while True:
		close = source.find(fence, end)
		if close < 0: return len(source)
		run_end = close+count
		while run_end < len(source) and source[run_end] == '`': run_end += 1
		if run_end-close == count: return run_end
		end = run_end

def comment_end(source: str, start: int, end: int) -> int:
	"""Retain comments discovered by any lexer helper in the active index.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	end : int
		Exclusive end of the comment discovered by a lexer helper.

	Returns
	-------
	int
		Unchanged exclusive comment end after recording its span.
	"""
	active = boundaries.get()
	if active is not None and active[0] is source and len(active) > 2:
		active[2].add(Span(start, end, 'comment'))
	return end

def opaque_end(source: str, start: int) -> int:
	"""Skip an escape, nested comment, quoted string, or raw text token.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.

	Returns
	-------
	int
		Exclusive lexical-token end, or ``start`` when no opaque token
		begins there.
	"""
	if source[start] not in '\\/"`': return start
	n = len(source)
	if source[start] == "\\":
		return min(start + 2, n)
	if source.startswith("//", start):
		end = source.find("\n", start)
		return comment_end(source, start, n if end < 0 else end)
	if source.startswith("/*", start):
		i, depth = start + 2, 1
		while i < n and depth:
			if source.startswith("/*", i):
				depth += 1
				i += 2
			elif source.startswith("*/", i):
				depth -= 1
				i += 2
			else:
				i += 1
		return comment_end(source, start, i)
	if source[start] == '"':
		i = start + 1
		while match := STRING_EDGE.search(source,i):
			i = match.start()
			if source[i]=='"':return i+1
			i += 2
		return n
	if source[start] == "`": return raw_end(source, start)
	return start

def math_end(source: str, start: int, stop: int | None=None) -> int | None:
	"""Find a math closer while skipping strings and injected code/content.

	Parameters
	----------
	source : str
		Unmodified Typst source.
	start : int
		Offset of the opening dollar delimiter.
	stop : int or None, optional
		Exclusive scope boundary, or the complete source length.

	Returns
	-------
	int or None
		Exclusive closing delimiter end, or no complete equation in this scope.
	"""
	limit=len(source) if stop is None else stop
	position=start+1
	while position<limit:
		end=opaque_end(source,position)
		if end!=position:position=end
		elif source[position]=='#':
			from tyx.core.code_boundaries import expression_end
			position=max(position+1,expression_end(source,position+1))
		elif source[position]=='$':return position+1
		else:position+=1
	return None


@cached_boundary
def balanced_end(source: str, start: int) -> int:
	"""Find the end of a balanced group, skipping lexical literals.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Offset of an opening parenthesis, bracket or brace.

	Returns
	-------
	int
		Exclusive group end, or the source end for an unclosed group.
	"""
	pairs = {"(": ")", "[": "]", "{": "}"}
	stack, i = [pairs[source[start]]], start + 1
	while i < len(source) and stack:
		if stack[-1] == ']' and source[i] == 'h' and (url := URL.match(source, i)):
			i = url.end()
			continue
		end = opaque_end(source, i)
		if end is not None and end != i:
			i = end
			continue
		if source[i] in pairs:
			stack.append(pairs[source[i]])
		elif source[i] == stack[-1]:
			stack.pop()
		i += 1
	return i

def statement_end(source: str, start: int) -> int:
	"""Read a conventional top-level declaration through its final line.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.

	Returns
	-------
	int
		Declaration end, including a terminating semicolon when present.
	"""
	i = start
	while i < len(source):
		if source[i] in "\n;])}":
			return i + (source[i] == ";")
		end = opaque_end(source, i)
		if end is not None and end != i:
			i = end
		elif source[i] in "([{":
			i = group_end(source,i) or len(source)
		else:
			i += 1
	return i

def for_loop_end(source: str, start: int) -> int | None:
	"""Find a for expression's body after its binding and iterable.

	``start`` points at the keyword, without a leading hash. Parenthesized
	bindings, calls and iterable expressions are skipped as complete groups;
	the loop body may be a code or content block. Incomplete headers stay
	conservative, while an open body extends to the available source end.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Offset of the ``for`` keyword, excluding any leading hash.

	Returns
	-------
	int or None
		Exclusive loop-body end, or no boundary for an incomplete header.
	"""
	match = IDENT.match(source, start)
	if match is None or match.group() != 'for': return None
	i = trivia_end(source, match.end())
	# Find the binding separator outside destructuring groups and comments.
	while i < len(source):
		i = trivia_end(source, i)
		if i >= len(source): return None
		if source[i] == '(':
			next_i = group_end(source, i)
			if next_i is None: return None
			i = next_i
			continue
		name = IDENT.match(source, i)
		if name is None: return None
		i = name.end()
		if name.group() == 'in': break
	else: return None
	has_value = False
	while i < len(source):
		previous = i
		i = trivia_end(source, i)
		if i >= len(source) or source[i] in ';]}': return None
		if source[i] in '[{' and has_value:
			return group_end(source, i) or len(source)
		# A new markup line is not part of an unfinished loop header. A body
		# on the next line, or a continued operator expression, remains valid.
		if has_value and '\n' in source[previous:i] and source[i] not in '(.+-*/': return None
		end = opaque_end(source, i)
		if end is not None and end != i:
			i = end
			has_value = True
		elif source[i] in '([{':
			next_i = group_end(source, i)
			if next_i is None: return None
			i = next_i
			has_value = True
		elif (name := IDENT.match(source, i)) is not None:
			i = name.end()
			has_value = name.group() not in ('and', 'or', 'not')
		elif source[i] in '+-*/%=<>!&|':
			i += 1
			has_value = False
		elif source[i] == '.':
			i += 1
		else: return None
	return None

def trivia_end(source: str, start: int) -> int:
	"""Skip whitespace and comments without consuming meaningful source.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	start : int
		Inclusive start of the affected range.

	Returns
	-------
	int
		Integer result of the requested calculation or lookup.
	"""
	while start < len(source):
		if source[start].isspace():
			start += 1
		elif source.startswith(("//", "/*"), start):
			start = opaque_end(source, start)
		else:
			break
	return start

@cached_boundary
def group_end(source: str, start: int) -> int | None:
	"""Return a closed group's end, respecting markup versus code strings.

	Unlike code strings, quotation marks in content blocks are ordinary smart
	quotes. Parentheses in prose do not have to balance. Injected code groups,
	escapes, comments, raw text, and math strings cannot close a content block.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.

	Returns
	-------
	int or None
		Exclusive closed-group end, or no end for an incomplete/mismatched
		group.
	"""
	markup = source[start] == "["
	closer = {"[": "]", "(": ")", "{": "}"}[source[start]]
	i = start + 1
	while i < len(source):
		if markup and source[i] == 'h' and (url := URL.match(source, i)):
			i = url.end()
			continue
		end: int | None = opaque_end(source, i) if not markup or source[i] != '"' else i
		if end is not None and end != i:
			i = end
			continue
		if source[i] == closer:
			return i + 1
		if not markup and source[i] in ")]}":
			return None
		if source[i] == "$":
			closed=math_end(source,i)
			if closed is None:return None
			i=closed
			continue
		if markup and source[i] == "#":
			from tyx.core.code_boundaries import expression_end
			end=expression_end(source,i+1)
			i=max(i+1,end)
			continue

		if source[i] == "[" or (not markup and source[i] in "({"):
			next_i = group_end(source, i)
			if next_i is None:
				return None
			i = next_i
		else:
			i += 1
	return None


def argument_spans(source: str, start: int, end: int) -> list[Span]:
	"""Split an argument interior at commas outside groups, strings and comments.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	end : int
		Exclusive Python character offset where the source range ends.

	Returns
	-------
	list of Span
		Top-level argument ranges split at commas outside nested lexical
		groups.
	"""
	parts, first, i = [], start, start
	while i < end:
		stop = opaque_end(source,i)
		if stop != i:
			i = stop
		elif source[i]=='$':
			closed=math_end(source,i,end)
			if closed is None:
				raise ValueError('Close equations in the argument list before applying.')
			i=closed
		elif source[i] in '([{':
			next_i = group_end(source,i)
			if next_i is None or next_i > end:
				raise ValueError('Close all argument groups before applying.')
			i = next_i
		elif source[i]==',':
			parts.append(Span(first,i,'arguments'))
			first = i+1
			i += 1
		else:
			i += 1
	parts.append(Span(first,end,'arguments'))
	return parts

