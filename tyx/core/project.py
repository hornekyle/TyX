"""Literal include graphs and source locations shared by the navigation docks."""
from __future__ import annotations
from typing import Iterable, Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	import pathlib


from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
import re

from tyx.core.document import Document
from tyx.core.lexing import trivia_end
from tyx.core.lexing import opaque_end


def literal_string(source: str) -> str:
	"""Decode a Typst path string, including its Unicode escapes.

	Parameters
	----------
	source : str
		Complete quoted Typst path literal to decode.

	Returns
	-------
	str
		Decoded literal path with Typst Unicode escapes interpreted.
	"""
	if len(source) < 2 or source[0] != '"' or source[-1] != '"':
		raise ValueError("Expected a literal path")
	text, i, result = source[1:-1], 0, []
	escapes = {'"': '"', '\\': '\\', 'n': '\n', 'r': '\r', 't': '\t'}
	while i < len(text):
		if text[i] != "\\":
			result.append(text[i]); i += 1
			continue
		i += 1
		if i < len(text) and text[i] in escapes:
			result.append(escapes[text[i]]); i += 1
		elif match := re.match(r"u\{([0-9a-fA-F]{1,6})\}", text[i:]):
			result.append(chr(int(match[1], 16))); i += match.end()
		else:
			raise ValueError("Unsupported path escape")
	return "".join(result)


INCLUDE = re.compile(r"#include\b")


def includes(document: Document) -> Iterator[tuple[Span, str | None]]:
	"""Yield literal include paths; report computed expressions as None.

	Parameters
	----------
	document : Document
		Document supplying canonical source and its syntax index.

	Yields
	------
	tuple of (Span, str or None)
		Include declaration and its literal path, or no path for a computed
		expression.
	"""
	text = document.text
	for span in document.index.commands:
		match = INCLUDE.match(text, span.start, span.end)
		if not match:
			continue
		start = trivia_end(text, match.end())
		if start < len(text) and text[start] == '"':
			end = opaque_end(text, start)
			trailing = text[end:span.end].strip().rstrip(';').strip()
			if trailing and not trailing.startswith(('//', '/*')):
				yield span, None
				continue
			try:
				yield span, literal_string(text[start:end])
			except (ValueError, OverflowError):
				yield span, None
		else:
			yield span, None


@dataclass(frozen=True)
class Location:
	document: Document
	span: Span | None = None


class ProjectIndex:
	"""Cache disk documents while always preferring live, unsaved tab buffers."""

	def __init__(self) -> None:
		self.cache: OrderedDict[Path, tuple[tuple[int, int], Document]] = OrderedDict()
		self.documents: list[Document] = []
		self.diagnostics: list[str] = []

	def read(self, path: pathlib.Path, open_documents: dict[pathlib.Path, Document], commands: Iterable[str]) -> Document:
		commands = tuple(commands)
		path = Path(path).resolve()
		if path in open_documents:
			self.cache.pop(path,None)
			return open_documents[path]
		stat = path.stat()
		stamp = (stat.st_mtime_ns, stat.st_size)
		cached = self.cache.get(path)
		if cached is None or cached[0] != stamp:
			cached = stamp, Document.load(path, commands)
			self.cache[path] = cached
		self.cache.move_to_end(path)
		while len(self.cache) > 256: self.cache.popitem(last=False)
		cached[1].inline_commands = tuple(commands)
		return cached[1]

	def collect(self, entry: Document, open_documents: dict[pathlib.Path, Document], commands: Iterable[str], *, root_directory: Path | None=None) -> list[Document]:
		self.documents, self.diagnostics = [], []
		commands = tuple(commands)
		root = root_directory or (entry.path.parent if entry.path else Path.cwd())
		seen: set[Path | int] = set()
		stack: set[Path | int] = set()
		def visit(document: Document) -> None:
			identity = document.path or id(document)
			if identity in stack:
				self.diagnostics.append(f"Include cycle: {document.path}")
				return
			if identity in seen:
				return
			if len(seen) >= 256:
				self.diagnostics.append("Include graph exceeds 256 files.")
				return
			seen.add(identity); stack.add(identity)
			document.inline_commands = tuple(commands)
			self.documents.append(document)
			base = document.path.parent if document.path else root
			for span, value in includes(document):
				if value is None or value.startswith('@'):
					self.diagnostics.append(f"Computed/package include is not indexed: {document.path or 'Untitled'}:{document.text.count(chr(10), 0, span.start)+1}")
					continue
				path = root / value.lstrip('/') if value.startswith('/') else base / value
				try:
					if root_directory is not None and not path.resolve().is_relative_to(root_directory):raise ValueError('Include escapes the archive project root.')
					visit(self.read(path, open_documents, commands))
				except (OSError, UnicodeError, ValueError) as error:
					self.diagnostics.append(f"Cannot include {path}: {error}")
			stack.remove(identity)
		visit(entry)
		return self.documents
