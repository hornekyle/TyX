"""Select only declarations that an equation preview actually depends upon."""
from __future__ import annotations

from functools import lru_cache
from pathlib import PurePosixPath
import re

from tyx.services.compilation import strings
from tyx.core.syntax import Index
from tyx.core.lexing import IDENT, opaque_end


def identifiers(source: str) -> set[str]:
	"""Collect identifier tokens without treating strings/comments as code.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.

	Returns
	-------
	set of str
		Identifier components appearing outside comments and string/raw
		literals.
	"""
	i, names = 0, set()
	while i < len(source):
		end = opaque_end(source, i)
		if end != i:
			i = end
			continue
		match = IDENT.match(source, i)
		if match:
			names.update(match.group().split("."))
			i = match.end()
		else:
			i += 1
	return names


def import_bindings(text: str) -> set[str] | None:
	"""Return imported local names, or None for imports requiring full context.

	Parameters
	----------
	text : str
		Complete Typst import declaration whose locally bound names are
		inspected.

	Returns
	-------
	set of str or None
		Imported local names, or no finite set for wildcard/computed
		imports.
	"""
	literals = list(strings(text))
	if not literals:
		return None
	start, end, path = literals[0]
	if not re.fullmatch(r"#import\s*", text[:start]):
		return None
	trailing = text[end:].strip().rstrip(";").strip()
	if trailing.startswith(":"):
		if "*" in trailing:
			return None
		bindings = set()
		for item in trailing[1:].split(","):
			match = re.match(r"\s*([\w-]+)(?:\s+as\s+([\w-]+))?", item)
			if match:
				bindings.add(match[2] or match[1])
		return bindings or None
	match = re.match(r"as\s+([\w-]+)", trailing)
	default_name = path.rsplit("/", 1)[-1].split(":", 1)[0] if path.startswith("@") else PurePosixPath(path).stem
	return {match[1]} if match else {default_name}


Declaration = tuple[str, frozenset[str] | None, frozenset[str]]
MAX_CACHED_CONTEXT_CHARS = 65536


def analyze_context(context: str) -> tuple[Declaration, ...]:
	"""Analyze immutable declaration bindings and identifier dependencies.

	Parameters
	----------
	context : str
		Typst declarations preceding an equation.

	Returns
	-------
	tuple of tuple
		Declaration source, bound names and dependency names, without retaining
		mutable parser indexes.
	"""
	declarations = []
	for span in Index(context).declarations:
		text = context[span.start:span.end]
		if span.kind == "import":
			bindings = import_bindings(text)
		elif span.kind == "let":
			match = re.match(r"#let\s+([\w-]+)", text)
			bindings = {match[1]} if match else None
		else:
			bindings = None  # Preserve supported text/math settings.
		declarations.append((text, None if bindings is None else frozenset(bindings), frozenset(identifiers(text))))
	return tuple(declarations)


# Retain analysis, never parser indexes. Large contexts bypass this small cache.
cached_context = lru_cache(maxsize=8)(analyze_context)


def equation_context(context: str, equation: str) -> str:
	"""Retain used bindings and their transitive dependencies in source order.

	Explicit imports used only by document layout or figure commands must not
	break unrelated mathematics. Wildcard/computed imports and dynamic eval
	remain conservative because their names cannot be determined statically.

	Parameters
	----------
	context : str
		Typst declarations available before the previewed equation.
	equation : str
		Equation source including its dollar delimiters.

	Returns
	-------
	str
		Required declarations retained in their original source order.
	"""
	declarations = cached_context(context) if len(context)<=MAX_CACHED_CONTEXT_CHARS else analyze_context(context)
	needed = identifiers(equation)
	selected: set[int] = set()
	if "eval" in needed:
		return context
	while True:
		previous = len(selected)
		for i, (text, bindings, dependencies) in enumerate(declarations):
			if i not in selected and (bindings is None or needed.intersection(bindings)):
				selected.add(i)
				needed.update(dependencies)
		if "eval" in needed:
			return context
		if len(selected) == previous:
			break
	return "\n".join(text for i, (text, _, _) in enumerate(declarations) if i in selected)
