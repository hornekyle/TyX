"""Persistent, bounded recent paths and an explicit off switch."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.settings.preferences import Preferences, DEFAULT_RECENT_FILE_LIMIT


def test_recent_files_persist_deduplicate_trim_and_preserve_other_settings(tmp_path: Path) -> None:
	"""Verify recent files persist deduplicate trim and preserve other settings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json')
	assert prefs.recent_file_limit==DEFAULT_RECENT_FILE_LIMIT and prefs.recent_files==[]
	paths=[str(tmp_path/name) for name in ('a.typ','b.typ','a.typ','c.typ')]
	prefs.save(recent_file_limit=2,recent_files=paths)
	loaded=Preferences(prefs.path)
	assert loaded.recent_files==paths[:2] and loaded.recent_file_limit==2
	loaded.save(toolbar_visible=False)
	assert Preferences(prefs.path).recent_files==paths[:2]
	loaded.save(recent_file_limit=0)
	assert loaded.recent_files==[] and json.loads((prefs.path.parent/'workspace.json').read_text())['recent_files']==[]
	loaded.save(recent_file_limit=10)
	assert Preferences(prefs.path).recent_files==[]


@pytest.mark.parametrize('bad',[-1,101,True,1.5,'5',None,{}])
def test_invalid_stored_recent_limit_falls_back_and_invalid_saves_refuse(tmp_path: Path,bad: Any) -> None:
	"""Verify invalid stored recent limit falls back and invalid saves refuse.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	bad : object
		Test case bad supplied to this regression check.
	"""
	path=tmp_path/'prefs.json';path.write_text(json.dumps({'recent_file_limit':bad,'recent_files':['relative.typ',None,'/good.typ','/good.typ','/bad\0.typ']}))
	prefs=Preferences(path)
	assert prefs.recent_file_limit==DEFAULT_RECENT_FILE_LIMIT and prefs.recent_files==['/good.typ']
	if bad is not None:
		before=path.read_bytes()
		with pytest.raises(ValueError):prefs.save(recent_file_limit=bad)
		assert path.read_bytes()==before
