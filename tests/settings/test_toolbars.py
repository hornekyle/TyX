"""Toolbar locations migrate safely and survive unrelated preference writes."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
import json
import pytest
from tyx.settings.preferences import Preferences
from tyx.settings.toolbars import toolbar_layout


def test_roundtrip_and_unrelated_saves(tmp_path: Path) -> None:
	"""Verify roundtrip and unrelated saves.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json')
	positions=toolbar_layout({'main':dict(edge='floating',row=0,order=0,geometry='700x34+40+50'),'tabs':dict(edge='bottom',row=1,order=1)})
	prefs.update(workspace=replace(prefs.snapshot().workspace,toolbar_layout=positions,toolbars_locked=True))
	prefs.save(mode='text')
	loaded=Preferences(prefs.path)
	assert loaded.toolbar_layout==positions and loaded.toolbars_locked


@pytest.mark.parametrize('value',[[],{'main':None},{'main':{'row':True}},{'tabs':{'row':2}},{'main':{'edge':'left'}},{'tabs':{'geometry':'nonsense'}}])
def test_invalid_layout_cannot_overwrite_saved_preferences(tmp_path: Path,value: object) -> None:
	"""Verify invalid layout cannot overwrite saved preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	value : object
		Value to validate, assign or convert.
	"""
	prefs=Preferences(tmp_path/'prefs.json');prefs.save();before=prefs.path.read_bytes()
	with pytest.raises(ValueError):
		prefs.update(workspace=replace(prefs.snapshot().workspace,toolbar_layout=value))
	assert prefs.path.read_bytes()==before
	(prefs.path.parent/'workspace.json').write_text(json.dumps({'toolbar_layout':value,'toolbars_locked':'yes'}))
	loaded=Preferences(prefs.path)
	assert loaded.toolbar_layout==toolbar_layout({}) and not loaded.toolbars_locked
