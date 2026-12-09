"""Plasma configuration precedence, live snapshots and Qt-free operation."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import pytest
from tyx.ui.themes.kde import palette_snapshot, color, DEFAULTS


def test_palette_uses_xdg_layers_and_preserves_config_files(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify palette uses xdg layers and preserves config files.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	user=tmp_path/'user';system=tmp_path/'system';data=tmp_path/'data'
	for path in (user,system,data):path.mkdir()
	monkeypatch.setenv('XDG_CONFIG_HOME',str(user));monkeypatch.setenv('XDG_CONFIG_DIRS',str(system))
	monkeypatch.setenv('XDG_DATA_HOME',str(data));monkeypatch.setenv('XDG_DATA_DIRS',str(tmp_path/'empty'))
	(system/'kdeglobals').write_text('[Colors:Window]\nBackgroundNormal=10,20,30\nForegroundNormal=230,231,232\n')
	(user/'kdeglobals').write_text('[Colors:Window]\nBackgroundNormal=32,33,34\n[General]\nfont=Noto Sans,11,-1,5,50,0\nColorScheme=Custom\n[KDE]\nwidgetStyle=irrelevant-style\n')
	(data/'color-schemes').mkdir();(data/'color-schemes'/'Custom.colors').write_text('[Colors:Selection]\nBackgroundNormal=120,70,160\n')
	before=(user/'kdeglobals').read_bytes();snapshot=palette_snapshot()
	assert snapshot['colors']['window']=='#202122'
	assert snapshot['colors']['text']=='#e6e7e8'
	assert snapshot['colors']['highlight']=='#7846a0'
	assert snapshot['font']==('Noto Sans',11)
	assert (user/'kdeglobals').read_bytes()==before
	(user/'kdeglobals').write_text('[Colors:Window]\nBackgroundNormal=1,2,3\n')
	assert palette_snapshot()['fingerprint']!=snapshot['fingerprint']
	assert palette_snapshot()['colors']['window']=='#010203'


@pytest.mark.parametrize('value',['bad','-1,0,0','256,0,0','#nope00'])
def test_invalid_colors_fall_back(value: Any) -> None:
	"""Verify invalid colors fall back.

	Parameters
	----------
	value : object
		Value to validate, assign or convert.
	"""
	assert color(value,'#123456')=='#123456'


def test_removed_theme_preference_migrates_to_plasma(tmp_path: Path) -> None:
	"""Verify removed theme preference migrates to plasma.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	import json
	from tyx.settings.preferences import Preferences
	path=tmp_path/'preferences.json';path.write_text(json.dumps({'theme':'KDE Union'}))
	prefs=Preferences(path)
	assert prefs.theme=='KDE Plasma'
	prefs.save()
	assert Preferences(path).theme=='KDE Plasma'
