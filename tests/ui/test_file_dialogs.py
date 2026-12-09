"""Filesystem listing rules for the classic custom file chooser."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from tyx.ui.dialogs.files import scan_directory, format_size


def test_scan_filters_files_keeps_folders_and_handles_uppercase(tmp_path: Path) -> None:
	"""Verify scan filters files keeps folders and handles uppercase.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path/'Folder').mkdir()
	for name in ('notes.typ', 'OTHER.TYP', 'image.png', '.hidden.typ'):
		(tmp_path/name).write_text('test')
	entries = scan_directory(tmp_path, ['*.typ'], False)
	assert {entry.path.name for entry in entries} == {'Folder', 'notes.typ', 'OTHER.TYP'}
	assert next(entry for entry in entries if entry.path.name=='Folder').directory
	assert '.hidden.typ' in {entry.path.name for entry in scan_directory(tmp_path, ['*.typ'], True)}
	assert 'image.png' in {entry.path.name for entry in scan_directory(tmp_path, ['*.png', '*.jpeg'], False)}


def test_file_sizes() -> None:
	"""Verify file sizes."""
	assert format_size(123) == '123 B'
	assert format_size(1024) == '1.0 KB'
	assert format_size(1536*1024) == '1.5 MB'
