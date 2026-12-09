"""Compile virtual source files at their real document-relative location."""
from __future__ import annotations
from typing import Any, Iterator, Literal, TYPE_CHECKING, cast

if TYPE_CHECKING:
	import typst


import json
import os
from pathlib import Path
import re
from threading import Lock

from tyx.core.lexing import opaque_end


def strings(source: str) -> Iterator[tuple[int, int, str]]:
	"""Yield code string literals and offsets, excluding comments and raw text.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.

	Yields
	------
	tuple of (int, int, str)
		Literal start, exclusive end and decoded string value.
	"""
	i = 0
	while i < len(source):
		end = opaque_end(source, i)
		if source[i] == '"':
			try:
				yield i, end, json.loads(source[i:end])
			except ValueError:
				pass
		i = end if end != i else i + 1


def project_root(source: str, directory: str | Path) -> Path:
	"""Infer the common ancestor needed by literal local dependencies.

	The source directory remains the virtual input's directory. Parent-relative
	imports and assets can therefore use their original paths without granting
	the compiler an unrelated, blanket filesystem root.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	directory : str or pathlib.Path
		Directory resolved relative to the document when not absolute.

	Returns
	-------
	pathlib.Path
		Common ancestor needed by literal local imports and assets.
	"""
	directory = Path(directory).resolve()
	folders = [directory]
	queue = [(source, directory)]
	visited: set[Path] = set()
	while queue and len(visited) < 256:
		text, base = queue.pop()
		for start, end, value in strings(text):
			if not isinstance(value, str) or value.startswith(("@", "/")):
				continue
			is_module = re.search(r"\b(?:import|include)\s*$", text[:start]) is not None
			if not is_module and not value.startswith("../"):
				continue
			path = (base / value).resolve()
			folders.append(path.parent)
			if is_module and path.suffix == ".typ" and path not in visited:
				visited.add(path)
				try:
					queue.append((path.read_text(encoding="utf-8-sig"), path.parent))
				except (OSError, UnicodeError):
					# Let Typst report a genuine missing/unreadable required module.
					pass
	return Path(os.path.commonpath(folders))


_font_collection: typst.Fonts | None = None
_font_lock = Lock()


def preview_fonts() -> typst.Fonts:
	"""Reuse native font data across previews and rendering threads.

	Creating ``typst.Fonts`` rescans fonts and is expensive. Each compilation
	still gets a fresh Typst world, so imports and assets are read anew.

	Returns
	-------
	typst.Fonts
		Shared native font collection for this process.
	"""
	import typst
	global _font_collection
	with _font_lock:
		if _font_collection is None: _font_collection = typst.Fonts()
		return _font_collection


def _compile(source: str, directory: str | Path, *, output_format: Literal['pdf', 'png'],
	ppi: float = 144.0, strict_root: bool = False, root_directory: str | Path | None = None) -> tuple[bytes, ...]:
	"""Compile Typst source with the selected paths and output settings.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	directory : str | Path
		Directory used to resolve or store the operation files.
	output_format : Literal['pdf', 'png']
		Output format used by this operation.
	ppi : float, optional
		Ppi used by this operation.
	strict_root : bool, optional
		Whether to enable strict root for this operation.
	root_directory : str | Path | None, optional
		Root directory used by this operation.

	Returns
	-------
	tuple[bytes, ...]
		Collected values in the order and structure defined by this
		operation.
	"""
	import typst
	directory = Path(directory).resolve()
	if root_directory is not None: root = Path(root_directory).resolve()
	elif strict_root: root = directory
	else: root = project_root(source, directory)
	try: relative = directory.relative_to(root)
	except ValueError:
		raise ValueError(f'Document folder {directory} is outside the preview project root {root}. Choose a preview root containing the document and its dependencies.') from None
	name = (relative / '__tyx_preview__.typ').as_posix()
	# typst's shipped stubs omit virtual-file input and multipage raster output.
	# Normalize that native boundary immediately; no application API exposes it.
	output: object = cast(Any, typst).compile({name: source.encode('utf-8')},
		root=str(root), font_paths=preview_fonts(), format=output_format, ppi=ppi)
	if isinstance(output, bytes): return (output,)
	if isinstance(output, list) and all(isinstance(page, bytes) for page in output):
		return tuple(cast(list[bytes], output))
	raise TypeError('Typst returned an invalid compilation result.')


def compile_source(source: str, directory: str | Path, *, strict_root: bool = False,
	root_directory: str | Path | None = None) -> bytes:
	"""Compile virtual source to one PDF buffer.

	Parameters
	----------
	source : str
		Complete Typst source to compile.
	directory : str or pathlib.Path
		Document directory used to resolve relative imports and assets.
	strict_root : bool, optional
		Use the document directory as a fixed compiler root.
	root_directory : str or pathlib.Path, optional
		Explicit compiler root containing the document directory.

	Returns
	-------
	bytes
		Complete PDF, including all document pages.
	"""
	pages = _compile(source, directory, output_format='pdf', strict_root=strict_root,
		root_directory=root_directory)
	if len(pages) != 1: raise ValueError('Typst did not return a single PDF buffer.')
	return pages[0]


def compile_pages(source: str, directory: str | Path, *, ppi: float = 144.0,
	strict_root: bool = False, root_directory: str | Path | None = None) -> tuple[bytes, ...]:
	"""Compile virtual source to PNG pages with a uniform result shape.

	Parameters
	----------
	source : str
		Complete Typst source to compile.
	directory : str or pathlib.Path
		Document directory used to resolve relative imports and assets.
	ppi : float, optional
		Raster resolution in pixels per inch.
	strict_root : bool, optional
		Use the document directory as a fixed compiler root.
	root_directory : str or pathlib.Path, optional
		Explicit compiler root containing the document directory.

	Returns
	-------
	tuple of bytes
		One PNG buffer per page, including a one-item tuple for one page.
	"""
	return _compile(source, directory, output_format='png', ppi=ppi,
		strict_root=strict_root, root_directory=root_directory)

