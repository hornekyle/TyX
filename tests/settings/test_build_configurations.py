"""Named build settings and active-profile persistence."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import json
import pytest
from tyx.settings.preferences import Preferences
from tyx.settings.build_configurations import BUILD_DEFAULTS


def test_legacy_build_settings_become_default_profile(tmp_path: Path) -> None:
	"""Verify legacy build settings become default profile.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';path.write_text(json.dumps(dict(build_command='make report',build_directory='../build',preview_root='..',render_figures=False,render_inline_commands=False,render_threads=6)))
	prefs=Preferences(path)
	assert prefs.active_build_configuration=='Default'
	assert prefs.build_configurations['Default']==dict(build_command='make report',build_directory='../build',preview_root='..',render_figures=False,render_inline_commands=False,render_threads=6,build_method='shell',archive_typst_arguments='')
	prefs.save(mode='icons');loaded=Preferences(path)
	assert loaded.build_configurations==prefs.build_configurations


def test_switch_profiles_updates_every_legacy_field_and_preserves_other_profiles(tmp_path: Path) -> None:
	"""Verify switch profiles updates every legacy field.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json')
	profiles={'Shell':dict(BUILD_DEFAULTS,build_command='echo one'),'Native':dict(BUILD_DEFAULTS,build_method='typst',build_directory='build',preview_root='..',render_figures=False,render_inline_commands=False,render_threads=2)}
	prefs.save(build_configurations=profiles,active_build_configuration='Native')
	assert (prefs.build_method,prefs.build_directory,prefs.preview_root,prefs.render_threads)==('typst','build','..',2)
	assert not prefs.render_figures and not prefs.render_inline_commands
	prefs.save(build_command='legacy update');assert prefs.build_configurations['Native']['build_command']=='legacy update'
	assert prefs.build_configurations['Shell']['build_command']=='echo one'
	prefs.save(active_build_configuration='Shell');assert prefs.build_command=='echo one' and prefs.render_threads==4
	loaded=Preferences(prefs.path);assert loaded.active_build_configuration=='Shell' and loaded.build_configurations==prefs.build_configurations


@pytest.mark.parametrize('profiles,active',[({},'Default'),({'':'bad'},''),({'One':BUILD_DEFAULTS,'one':BUILD_DEFAULTS},'One'),({'One':dict(BUILD_DEFAULTS,render_threads=0)},'One'),({'One':dict(BUILD_DEFAULTS,build_method='invalid')},'One'),({'One':BUILD_DEFAULTS},'missing')])
def test_invalid_profile_updates_do_not_write_preferences(tmp_path: Path,profiles: dict[str,object],active: str) -> None:
	"""Verify invalid profile updates do not write preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	profiles : dict[str, object]
		Test case profiles supplied to this regression check.
	active : str
		Test case active supplied to this regression check.
	"""
	prefs=Preferences(tmp_path/'prefs.json');prefs.save();before=prefs.path.read_bytes();state=deepcopy(prefs.build_configurations)
	with pytest.raises(ValueError):prefs.save(build_configurations=profiles,active_build_configuration=active)
	assert prefs.path.read_bytes()==before and prefs.build_configurations==state


def test_invalid_stored_profiles_fall_back_to_existing_build_settings(tmp_path: Path) -> None:
	"""Verify invalid stored profiles fall back to existing build settings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'prefs.json';path.write_text(json.dumps(dict(build_command='keep',build_method='bad',build_configurations={'broken':False})))
	prefs=Preferences(path);assert prefs.build_command=='keep' and prefs.build_method=='shell' and prefs.active_build_configuration=='Default'


def test_empty_configurations_stay_empty_through_edits_and_reload(tmp_path: Path) -> None:
	"""Verify empty configurations stay empty through edits and reload.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json')
	assert prefs.build_configurations=={} and prefs.active_build_configuration==''
	prefs.save(build_command='unnamed build',render_threads=6)
	loaded=Preferences(prefs.path)
	assert loaded.build_configurations=={} and loaded.active_build_configuration==''
	assert loaded.build_command=='unnamed build' and loaded.render_threads==6
	loaded.save(build_configurations={'Named':BUILD_DEFAULTS},active_build_configuration='Named')
	loaded.apply(Preferences.defaults())
	assert Preferences(prefs.path).build_configurations=={}
