"""Discrete zoom normalization and persistence enforce the same limits."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.settings.zoom import normalize_zoom
from tyx.settings.preferences import Preferences


@pytest.mark.parametrize('value,expected',[(25,30),(30,30),(104,100),(105,110),(125,130),(135,140),(399,400),(500,400),(-1,30),(float('nan'),100)])
def test_zoom_steps(value: Any,expected: Any) -> None:
	"""Verify zoom steps.

	Parameters
	----------
	value : object
		Value to validate, assign or convert.
	expected : object
		Test case expected supplied to this regression check.
	"""
	assert normalize_zoom(value)==expected


def test_legacy_default_zoom_migrates_and_new_settings_are_validated(tmp_path: Path) -> None:
	"""Verify legacy default zoom migrates and new settings are validated.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	path.write_text(json.dumps({'default_zoom':135}))
	prefs=Preferences(path)
	assert prefs.default_zoom==140
	prefs.save();assert Preferences(path).default_zoom==140
	for invalid in (25,135,401,True):
		with pytest.raises(ValueError): prefs.save(default_zoom=invalid)
	for valid in range(30,401,10):
		prefs.save(default_zoom=valid)
		assert Preferences(path).default_zoom==valid
