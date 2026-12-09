"""File-type routing and viewer lifecycle contracts without UI imports."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol


class ViewerBackend(Protocol):
	"""Read-only viewer resources owned by a document session."""
	def reload(self) -> None:
		"""Reload the viewer backend."""
		...
	def close(self) -> None:
		"""Close the viewer backend and release its resources."""
		...


@dataclass(frozen=True)
class FileType:
	key: str
	label: str
	suffixes: tuple[str,...]
	action: Literal['edit','import','view']


FILE_TYPES = (
	FileType('typz','Typst projects',('.typz',),'edit'),
	FileType('typst','Typst documents',('.typ',),'edit'),
	FileType('markdown','Markdown documents',('.md','.markdown','.mdown','.mkd'),'edit'),
	FileType('lyx','LyX documents',('.lyx',),'import'),
	FileType('image','Images',('.png','.jpg','.jpeg','.jpe','.gif','.bmp','.dib','.tif','.tiff','.webp','.ico','.avif','.svg'),'view'),
	FileType('pdf','PDF documents',('.pdf',),'view'),
)


def file_type(path: str | Path) -> FileType | None:
	"""Identify the supported document or viewer type for a path.

	Parameters
	----------
	path : str | Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	FileType | None
		Result of the operation, or None when no value is available.
	"""
	suffix=Path(path).suffix.lower()
	return next((kind for kind in FILE_TYPES if suffix in kind.suffixes),None)


def open_file_filters() -> list[tuple[str,str]]:
	"""Return the file-type filters offered by Open dialogs.

	Returns
	-------
	list[tuple[str, str]]
		The file-type filters offered by Open dialogs.
	"""
	patterns=[' '.join('*'+suffix for suffix in kind.suffixes) for kind in FILE_TYPES]
	return [('Documents',' '.join(patterns)),*((kind.label,pattern) for kind,pattern in zip(FILE_TYPES,patterns)),('All files','*')]
