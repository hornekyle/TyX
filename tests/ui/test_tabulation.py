"""One logical tab width controls editing and persistent configuration."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.ui.editor.indentation import indented_edits
from tyx.settings.preferences import Preferences
from tyx.ui.editor.tabulation import indent_columns


def test_tab_width_default_validation_and_persistence(tmp_path: Path) -> None:
	"""Verify tab width default validation and persistence.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'settings.json'
	prefs=Preferences(path);assert prefs.tab_width==2
	prefs.save(tab_width=2.5);prefs.save(mode='text')
	assert Preferences(path).tab_width==2.5
	before={item.path: item.path.read_bytes() for item in prefs.configuration_files()}
	for invalid in [0,0.25,17,True,float('nan'),float('inf'),'8']:
		with pytest.raises(ValueError):prefs.save(tab_width=invalid)
		assert {file: file.read_bytes() for file in before}==before
	path=tmp_path/'invalid'/'settings.json'
	path.parent.mkdir()
	path.write_text(json.dumps({'tab_width':0}))
	assert Preferences(path).tab_width==2


@pytest.mark.parametrize('width',[2,4,6,8])
def test_outdent_removes_one_configured_unit_including_mixed_whitespace(width: int) -> None:
	"""Verify outdent removes one configured unit including mixed whitespace.

	Parameters
	----------
	width : int
		Available or requested horizontal extent.
	"""
	for prefix in [' '*(width*2),'\t',' \t',' '*(width*2)+'  ','\t  ',' \t\t']:
		source=prefix+'text'
		edits,_,_=indented_edits(source,0,len(source),True,tab_width=width)
		a,b,value=edits[0];result=source[:a]+value+source[b:]
		remaining=result[:-4]
		assert indent_columns(remaining,width)==max(0,indent_columns(prefix,width)-width)


def test_legacy_space_count_migrates_once(tmp_path: Path) -> None:
	"""Verify legacy space count migrates once.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'settings.json'
	path.write_text(json.dumps({'tab_width':6}))
	prefs=Preferences(path)
	assert prefs.tab_width==3
	prefs.save(mode='text')
	editing=next(item.path for item in prefs.configuration_files() if item.category=='Editing')
	assert json.loads(editing.read_text())['tab_width_unit']=='em'
	assert Preferences(path).tab_width==3


def test_fractional_em_outdent_uses_measured_space_width() -> None:
	"""Verify fractional em outdent uses measured space width."""
	source='     text'
	edits,_,_=indented_edits(source,0,len(source),True,tab_width=2.5,space_width=0.6)
	assert edits==[(0,5,'')]
