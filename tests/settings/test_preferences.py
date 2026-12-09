from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from tyx.settings.preferences import Preferences


def test_missing_corrupt_and_unknown_preferences(tmp_path: Path) -> None:
	"""Verify missing corrupt and unknown preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / "preferences.json"
	assert Preferences(path).toolbar_display == "both"
	for value in ("broken json", "[]", '{"toolbar_display": "unknown"}'):
		path.write_text(value)
		assert Preferences(path).toolbar_display == "both"


def test_preferences_round_trip(tmp_path: Path) -> None:
	"""Verify preferences round trip.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / "nested" / "preferences.json"
	for mode in Preferences.MODES:
		Preferences(path).save(mode)
		assert Preferences(path).toolbar_display == mode


def test_background_default_validation_and_legacy_settings(tmp_path: Path) -> None:
	"""Verify background default validation and legacy settings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / 'preferences.json'
	assert Preferences(path).editor_background == Preferences.DEFAULT_EDITOR_BACKGROUND
	for color in (None, 42, 'red', '#123', '#xyzxyz', {'color': '#ffffff'}):
		path.write_text(__import__('json').dumps({'toolbar_display': 'icons', 'editor_background': color}))
		prefs = Preferences(path)
		assert prefs.toolbar_display == 'icons'
		assert prefs.editor_background == Preferences.DEFAULT_EDITOR_BACKGROUND
	path.write_text('{"toolbar_display": "text"}')
	assert Preferences(path).toolbar_display == 'text'
	assert Preferences(path).editor_background == Preferences.DEFAULT_EDITOR_BACKGROUND


def test_background_and_toolbar_preferences_preserve_each_other(tmp_path: Path) -> None:
	"""Verify background and toolbar preferences preserve each other.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / 'preferences.json'
	prefs = Preferences(path)
	prefs.save(editor_background='#FFEEDD')
	assert Preferences(path).editor_background == '#ffeedd'
	prefs.save('icons')
	prefs = Preferences(path)
	assert prefs.toolbar_display == 'icons'
	assert prefs.editor_background == '#ffeedd'
	prefs.save(editor_background=Preferences.DEFAULT_EDITOR_BACKGROUND)
	assert Preferences(path).toolbar_display == 'icons'
	assert Preferences(path).editor_background == Preferences.DEFAULT_EDITOR_BACKGROUND


def test_workspace_settings_persist_together(tmp_path: Path) -> None:
	"""Verify workspace settings persist together.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'preferences.json')
	prefs.save('icons','#eeddcc',['note'],theme='clam',build_command='make',build_directory='../build',default_zoom=150,docks={'references':'top','outline':'floating'})
	loaded=Preferences(prefs.path)
	assert (loaded.theme,loaded.build_command,loaded.build_directory,loaded.default_zoom)==('clam','make','../build',150)
	assert loaded.docks=={'references':'top','outline':'floating','build_output':'hidden','find_replace':'hidden','archive':'hidden'}
	# An individual appearance update preserves all other preferences.
	loaded.save(editor_background='#abcdef')
	assert Preferences(prefs.path).build_command=='make'


def test_build_output_dock_migrates_legacy_settings(tmp_path: Path) -> None:
	"""Verify build output dock migrates legacy settings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path/'preferences.json'
	path.write_text('{"docks":{"references":"top","outline":"right"}}')
	prefs = Preferences(path)
	assert prefs.docks=={'references':'top','outline':'right','build_output':'hidden','find_replace':'hidden','archive':'hidden'}
	prefs.save(docks={**prefs.docks,'build_output':'floating'})
	assert Preferences(path).docks['build_output']=='floating'


def test_invalid_saved_defaults_are_independent_between_instances(tmp_path: Path) -> None:
	"""Keep recovered mutable defaults isolated across settings instances.

	Parameters
	----------
	tmp_path : Path
		Temporary settings directory.
	"""
	import json
	path = tmp_path/'preferences.json'
	path.write_text(json.dumps({'editor_fonts': False, 'shortcuts': False, 'dock_sizes': False, 'toolbar_layout': False}))
	first, second = Preferences(path), Preferences(path)
	first.editor_fonts['body']['family'] = 'Changed'
	first.shortcuts['save'] = '<F12>'
	first.dock_sizes['outline'] = 999
	first.toolbar_layout['main'] = {'row': 99}
	assert second.editor_fonts['body']['family'] != 'Changed'
	assert second.shortcuts['save'] != '<F12>'
	assert second.dock_sizes.get('outline') != 999
	assert second.toolbar_layout.get('main') != {'row': 99}
