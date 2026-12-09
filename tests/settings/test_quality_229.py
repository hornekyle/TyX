"""User-controlled patterns, paths and stored settings fail predictably."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.core.search import find_matches
from tyx.ui.dialogs.files import dialog_path, format_modified
from tyx.settings.preferences import Preferences
from tyx.settings.zoom import normalize_zoom


@pytest.mark.parametrize('pattern',['x{99999999999999999999999}','('*1200])
def test_excessive_regex_reports_validation_error(pattern: Any) -> None:
	"""Verify excessive regex reports validation error.

	Parameters
	----------
	pattern : object
		Pattern used to recognize matching source content.
	"""
	with pytest.raises(ValueError,match='Invalid regular expression'):find_matches('Text',pattern,regex=True)


def test_path_and_timestamp_validation(tmp_path: Path) -> None:
	"""Verify path and timestamp validation.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	assert dialog_path('notes.typ',tmp_path)==tmp_path/'notes.typ'
	with pytest.raises(ValueError,match='invalid character'):dialog_path('bad\0name')
	for value in (1e30,float('inf'),float('nan')):assert format_modified(value)=='Unknown'


def test_huge_stored_zoom_uses_safe_default(tmp_path: Path) -> None:
	"""Verify huge stored zoom uses safe default.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	value=10**1000
	assert normalize_zoom(value)==100
	path=tmp_path/'preferences.json';path.write_text(json.dumps({'default_zoom':value}))
	assert Preferences(path).default_zoom==100
