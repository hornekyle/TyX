"""Preview root persists independently, with a one-time legacy migration."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.settings.preferences import Preferences


def test_default_and_independent_persistent_directories(tmp_path: Path) -> None:
	"""Verify default and independent persistent directories.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	prefs=Preferences(path)
	assert prefs.preview_root=='.'
	prefs.save(build_directory='../build',preview_root='../assets')
	prefs=Preferences(path)
	assert prefs.build_directory=='../build' and prefs.preview_root=='../assets'
	prefs.save(build_directory='/different/build')
	prefs.save('icons')
	assert Preferences(path).preview_root=='../assets'
	prefs.save(preview_root='/other/preview')
	assert Preferences(path).build_directory=='/different/build'
	assert Preferences(path).preview_root=='/other/preview'


def test_old_preview_location_is_migrated_once(tmp_path: Path) -> None:
	"""Verify old preview location is migrated once.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';path.write_text(json.dumps({'build_directory':'../old-root'}))
	prefs=Preferences(path)
	assert prefs.preview_root=='../old-root'
	prefs.save(build_directory='../new-build')
	loaded=Preferences(path)
	assert loaded.preview_root=='../old-root' and loaded.build_directory=='../new-build'


def test_invalid_preview_root_type_does_not_replace_preferences(tmp_path: Path) -> None:
	"""Verify invalid preview root type does not replace preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';path.write_text(json.dumps({'preview_root':False}))
	prefs=Preferences(path)
	assert prefs.preview_root=='.'
	before=path.read_bytes()
	with pytest.raises(ValueError,match='preview root'):
		prefs.save(preview_root=['bad'])
	assert path.read_bytes()==before
