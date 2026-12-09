"""Independent, persistent body-rendering settings with safe legacy defaults."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.settings.preferences import Preferences


def test_rendering_defaults_and_independent_persistence(tmp_path: Path) -> None:
	"""Verify rendering defaults and independent persistence.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';prefs=Preferences(path)
	assert prefs.render_figures and prefs.render_inline_commands
	prefs.save(render_figures=False)
	loaded=Preferences(path)
	assert not loaded.render_figures and loaded.render_inline_commands
	loaded.save(render_inline_commands=False)
	loaded.save('icons')
	loaded=Preferences(path)
	assert not loaded.render_figures and not loaded.render_inline_commands
	loaded.save(render_figures=True)
	assert Preferences(path).render_figures and not Preferences(path).render_inline_commands


def test_invalid_rendering_settings_do_not_overwrite_preferences(tmp_path: Path) -> None:
	"""Verify invalid rendering settings do not overwrite preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	path.write_text(json.dumps(dict(render_figures='false',render_inline_commands=0)))
	prefs=Preferences(path)
	assert prefs.render_figures and prefs.render_inline_commands
	before=path.read_bytes()
	for name in ('render_figures','render_inline_commands'):
		with pytest.raises(ValueError,match='Rendering options'):
			prefs.save(**{name:'false'})
		assert path.read_bytes()==before
