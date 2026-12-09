"""Portable settings preserve all groups and reject malformed input."""
from __future__ import annotations
from dataclasses import replace
import json
import zipfile
from pathlib import Path
import pytest
from tyx.settings.preferences import Preferences
from tyx.settings.transfer import export_colors,import_colors,export_settings,import_settings


def test_full_settings_roundtrip_includes_workspace_and_profiles(tmp_path: Path) -> None:
	"""Verify full settings roundtrip includes workspace and profiles.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json');old=prefs.snapshot()
	custom=replace(old,workspace=replace(old.workspace,default_zoom=140,toolbars_locked=True,toolbar_layout={'main':dict(edge='bottom',row=1,order=0),'tabs':dict(edge='top',row=0,order=0)}))
	prefs.apply(custom);snapshot=prefs.snapshot();path=tmp_path/'settings.zip'
	export_settings(path,snapshot)
	assert import_settings(path,old)==snapshot
	assert not (tmp_path/'other.json').exists()


def test_color_scheme_roundtrip_and_invalid_data(tmp_path: Path) -> None:
	"""Verify color scheme roundtrip and invalid data.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json');colors=dict(prefs.editor_colors,background='#aAbBcC')
	path=tmp_path/'colors.json';export_colors(path,colors)
	assert import_colors(path)==dict(colors,background='#aabbcc')
	data=json.loads(path.read_text());data['values']['foreground']='invalid';path.write_text(json.dumps(data))
	with pytest.raises(ValueError):import_colors(path)


@pytest.mark.parametrize('filename,change',[('preferences.json',{'toolbar_visible':'false'}),('workspace.json',{'default_zoom':True}),('editor-colors.json',{'editor_colors':[]}),('workspace.json',{'recent_files':[17]}),('editing.json',{'invented':1})])
def test_bad_settings_never_mutate_current_preferences(tmp_path: Path,filename: str,change: dict[str,object]) -> None:
	"""Verify bad settings never mutate current preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	filename : str
		Name or path of the file being processed.
	change : dict[str, object]
		Test case change supplied to this regression check.
	"""
	prefs=Preferences(tmp_path/'prefs.json');prefs.save();before={item.path:item.path.read_bytes() for item in prefs.configuration_files()};path=tmp_path/'bad.zip'
	export_settings(path,prefs.snapshot())
	with zipfile.ZipFile(path) as archive:data={item:archive.read(item) for item in archive.namelist()}
	values=json.loads(data[filename]);values.update(change);data[filename]=json.dumps(values).encode()
	with zipfile.ZipFile(path,'w') as archive:
		for name,payload in data.items():archive.writestr(name,payload)
	with pytest.raises(ValueError):import_settings(path,prefs.snapshot())
	assert all(item.read_bytes()==raw for item,raw in before.items())
