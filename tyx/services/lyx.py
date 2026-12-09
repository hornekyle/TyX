"""Bounded LyX loading and explicit Typst import output."""
from __future__ import annotations
import os
from pathlib import Path
import tempfile
from tyx.core.lyx import LyXDocument, parse_lyx
from tyx.core.lyx.parser import DEFAULT_LIMIT
from tyx.core.lyx.importer import LyXImport, import_lyx


def import_lyx_file(path: str | Path) -> LyXImport:
	"""Read a LyX document and convert its layout and mathematics to Typst.

	Parameters
	----------
	path : str or pathlib.Path
		Native document to import without modifying it.

	Returns
	-------
	LyXImport
		Editable source and conversion findings; no assets are read or copied.

	Raises
	------
	OSError
		The source cannot be read.
	ValueError
		The input is malformed, undecodable or exceeds the parser limit.
	"""
	return import_lyx(read_lyx(path))


def write_lyx_import(source_path: str | Path, output_path: str | Path) -> LyXImport:
	"""Convert LyX to UTF-8 Typst and atomically write the requested output.

	Parameters
	----------
	source_path : str or pathlib.Path
		Plain or gzip-compressed native LyX document.
	output_path : str or pathlib.Path
		Typst destination in an existing directory. Existing output is replaced.

	Returns
	-------
	LyXImport
		The same source and findings produced by graphical import.

	Raises
	------
	OSError
		Input cannot be read or output cannot be written.
	ValueError
		Input is malformed or output aliases the original LyX document.
	"""
	source=Path(source_path).expanduser().resolve()
	output=Path(output_path).expanduser().resolve()
	if source==output or output.exists() and source.samefile(output):
		raise ValueError('The import output must not overwrite the original LyX document.')
	result=import_lyx_file(source)
	fd,temporary=tempfile.mkstemp(dir=output.parent,prefix='.tyx-import-')
	try:
		with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as stream:stream.write(result.text)
		os.replace(temporary,output)
	finally:Path(temporary).unlink(missing_ok=True)
	return result


def read_lyx(path: str | Path, *, max_bytes: int=DEFAULT_LIMIT) -> LyXDocument:
	"""Load a native LyX file without modifying it or following its dependencies.

	Parameters
	----------
	path : str or pathlib.Path
		Plain or gzip-compressed document to inspect.
	max_bytes : int, optional
		Maximum compressed/input and decompressed byte length.

	Returns
	-------
	LyXDocument
		Read-only structural inspection result.

	Raises
	------
	OSError
		The input cannot be read.
	LyXReadError
		Input exceeds the limit or has invalid gzip compression.
	ValueError
		The byte limit is not positive.
	"""
	if max_bytes<=0:raise ValueError('The byte limit must be positive.')
	with Path(path).open('rb') as source:data=source.read(max_bytes+1)
	return parse_lyx(data,max_bytes=max_bytes)
