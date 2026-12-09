"""Lossless configured command calls with arbitrary arguments and a body."""
from __future__ import annotations
from typing import Collection, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.source_types import Span


from dataclasses import dataclass
import re

from tyx.core.lexing import group_end, trivia_end


NAME = re.compile(r"(?:[^\W\d]|_)[\w-]*(?:\.(?:[^\W\d]|_)[\w-]*)*", re.UNICODE)
RESERVED = {"figure", "let", "import", "include", "set", "show"}


def normalize_commands(names: Iterable[str]) -> tuple[str, ...]:
	"""Validate a user-supplied list, allowing an optional leading #.

	Parameters
	----------
	names : iterable of str
		Names to validate or select, preserving their input order.

	Returns
	-------
	tuple of str
		Unique validated command names without leading hashes.
	"""
	if not isinstance(names, (list, tuple)):
		raise ValueError("Enter one command name per line.")
	result = []
	for name in names:
		if not isinstance(name, str):
			raise ValueError("Command names must be text.")
		name = name.strip().removeprefix("#")
		if not NAME.fullmatch(name) or name in RESERVED:
			raise ValueError(f"Invalid or reserved command name: {name!r}")
		if name not in result:
			result.append(name)
	return tuple(result)


@dataclass(frozen=True)
class CustomCommand:
	span: Span
	name: str
	arguments: Span
	argument_group: Span | None
	arguments_value: str
	body: Span
	label: Span | None


def command_at(source: str, start: int, names: Collection[str]) -> CustomCommand | None:
	"""Recognize #name(arguments)[body] or #name[body], with source trivia.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	names : collection of str
		Configured command names accepted by this recognizer.

	Returns
	-------
	CustomCommand or None
		Complete configured command, or no match at this source position.
	"""
	from tyx.core.lexing import IDENT, LABEL
	from tyx.core.source_types import Span
	if source[start:start+1] != "#":
		return None
	match = IDENT.match(source, start+1)
	if not match or match[0] not in names:
		return None
	name, name_end = match[0], match.end()
	i = trivia_end(source, name_end)
	argument_group = None
	arguments = Span(name_end, name_end, "arguments")
	if i < len(source) and source[i] == "(":
		end = group_end(source, i)
		if end is None:
			return None
		argument_group = Span(i, end, "argument_group")
		arguments = Span(i+1, end-1, "arguments")
		i = trivia_end(source, end)
	if i >= len(source) or source[i] != "[":
		return None
	body_start, body_end = i+1, group_end(source, i)
	if body_end is None:
		return None
	i = trivia_end(source, body_end)
	match = LABEL.match(source, i)
	label = Span(i, match.end(), "label", match[1]) if match else None
	return CustomCommand(Span(start, label.end if label else body_end, "custom_command", name), name, arguments, argument_group, source[arguments.start:arguments.end], Span(body_start, body_end-1, "body"), label)


def validate_arguments(value: str) -> None:
	"""Require a complete balanced argument list without evaluating user code.

	Parameters
	----------
	value : str
		Input value to decode or validate.
	"""
	if group_end("("+value+")", 0) != len(value)+2:
		raise ValueError("Close argument groups, strings, equations, and comments before applying.")
