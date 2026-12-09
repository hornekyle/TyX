"""Selective settings ZIPs preserve category boundaries and reject bad input."""
from __future__ import annotations
from pathlib import Path
from dataclasses import replace
import json
import zipfile
import pytest
from tyx.settings.preferences import Preferences
from tyx.settings.transfer import export_settings,import_settings,read_settings_archive,import_categories,category_names


def test_zip_contains_selected_configuration_files_and_all_by_default(tmp_path: Path) -> None:
	"""Verify zip contains selected configuration files and all by default.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'config/preferences.json');prefs.save(inline_commands=['note'])
	path=tmp_path/'all.zip';export_settings(path,prefs.snapshot())
	with zipfile.ZipFile(path) as archive:
		assert set(archive.namelist())=={item.path.name for item in prefs.configuration_files()}
		for item in prefs.configuration_files():assert archive.read(item.path.name)==item.path.read_bytes()
	export_settings(path,prefs.snapshot(),('Colors','Inline commands'))
	with zipfile.ZipFile(path) as archive:assert set(archive.namelist())=={'editor-colors.json','inline-commands.json'}
	assert tuple(read_settings_archive(path))==('Colors','Inline commands')


def test_partial_import_preserves_every_other_category(tmp_path: Path) -> None:
	"""Verify partial import preserves every other category.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json');old=prefs.snapshot()
	updated=replace(old,appearance=replace(old.appearance,editor_background='#123456',editor_colors=dict(old.appearance.editor_colors,background='#123456')),editing=replace(old.editing,inline_commands=('note',)),workspace=replace(old.workspace,default_zoom=150))
	path=tmp_path/'all.zip';export_settings(path,updated)
	loaded=import_settings(path,old,('Colors','Inline commands'))
	assert loaded.appearance.editor_colors['background']=='#123456' and loaded.editing.inline_commands==('note',)
	assert loaded.workspace==old.workspace and loaded.build==old.build and loaded.spelling==old.spelling
	assert loaded.appearance.editor_fonts==old.appearance.editor_fonts and loaded.appearance.theme==old.appearance.theme
	assert not prefs.path.exists()


def test_unsupported_or_empty_selection_never_overwrites_archive(tmp_path: Path) -> None:
	"""Verify unsupported or empty selection never overwrites archive.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json');path=tmp_path/'keep.zip';path.write_bytes(b'keep')
	for selected in ((),('unknown',)):
		with pytest.raises(ValueError):export_settings(path,prefs.snapshot(),selected)
		assert path.read_bytes()==b'keep'


@pytest.mark.parametrize('entries',[
	[('readme.txt','unrelated')],
	[('../editor-colors.json','{}')],
	[('/editor-colors.json','{}')],
	[('editor-colors.json','{}'),('copy/editor-colors.json','{}')],
	[('editing.json','broken')],
	[('editing.json','[]')],
	[('editing.json','x'*(4*1024*1024+1))],
])
def test_bad_archive_rejected_without_extracting(tmp_path: Path,entries: list[tuple[str,str]]) -> None:
	"""Verify bad archive rejected without extracting.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	entries : list[tuple[str, str]]
		Test case entries supplied to this regression check.
	"""
	path=tmp_path/'bad.zip'
	with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as archive:
		for name,data in entries:archive.writestr(name,data)
	with pytest.raises(ValueError):read_settings_archive(path)
	assert list(tmp_path.iterdir())==[path]


def test_unselected_invalid_category_is_not_applied(tmp_path: Path) -> None:
	"""Verify unselected invalid category is not applied.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'partial.zip'
	with zipfile.ZipFile(path,'w') as archive:
		archive.writestr('backup/inline-commands.json',json.dumps({'inline_commands':['note']}))
		archive.writestr('backup/editing.json',json.dumps({'tab_width':'invalid'}))
	payloads=read_settings_archive(path);prefs=Preferences(tmp_path/'prefs.json')
	assert import_categories(payloads,prefs.snapshot(),('Inline commands',)).editing.inline_commands==('note',)
	with pytest.raises(ValueError):import_categories(payloads,prefs.snapshot())
	assert len(category_names())==9
