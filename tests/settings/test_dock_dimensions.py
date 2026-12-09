"""Dock dimensions migrate, validate and survive unrelated preference writes."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.settings.preferences import Preferences
from tyx.settings.docks import DEFAULT_SIZES


def test_dock_sizes_and_floating_geometry_persist(tmp_path: Path) -> None:
	"""Verify dock sizes and floating geometry persist.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'settings.json';prefs=Preferences(path)
	assert prefs.dock_sizes==DEFAULT_SIZES and prefs.dock_geometry=={}
	prefs.save(dock_sizes={'left':350,'right':310,'top':150,'bottom':240},dock_geometry={'build_output':'850x420+45+55'})
	prefs.save(mode='text')
	loaded=Preferences(path)
	assert loaded.dock_sizes=={'left':350,'right':310,'top':150,'bottom':240}
	assert loaded.dock_geometry=={'build_output':'850x420+45+55'}


@pytest.mark.parametrize('field,value',[('dock_sizes',{'left':True}),('dock_sizes',{'left':0}),('dock_sizes',{'other':300}),('dock_geometry',{'outline':'garbage'}),('dock_geometry',{'outline':'1x1+2+3'}),('dock_geometry',{'unknown':'300x360'})])
def test_invalid_layout_never_overwrites_preferences(tmp_path: Path,field: Any,value: Any) -> None:
	"""Verify invalid layout never overwrites preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	field : object
		Test case field supplied to this regression check.
	value : object
		Value to validate, assign or convert.
	"""
	prefs=Preferences(tmp_path/'settings.json');prefs.save()
	before=prefs.path.read_bytes()
	with pytest.raises(ValueError):prefs.save(**{field:value})
	assert prefs.path.read_bytes()==before


def test_invalid_saved_layout_uses_safe_defaults(tmp_path: Path) -> None:
	"""Verify invalid saved layout uses safe defaults.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'settings.json';path.write_text(json.dumps({'dock_sizes':{'left':'bad'},'dock_geometry':[] }))
	prefs=Preferences(path)
	assert prefs.dock_sizes==DEFAULT_SIZES and prefs.dock_geometry=={}


def test_hidden_panel_edges_migrate_and_survive_unrelated_saves(tmp_path: Path) -> None:
	"""Verify hidden panel edges migrate and survive unrelated saves.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'settings.json';path.write_text(json.dumps({'docks':{'references':'hidden','outline':'top'}}))
	prefs=Preferences(path)
	assert prefs.dock_edges==dict(references='left',outline='top',build_output='bottom',find_replace='bottom',archive='left')
	prefs.save(dock_edges={'references':'right'},docks={'references':'hidden'})
	prefs.save(mode='icons')
	assert Preferences(path).dock_edges['references']=='right'
	before=path.read_bytes()
	with pytest.raises(ValueError):prefs.save(dock_edges={'references':'hidden'})
	assert path.read_bytes()==before
