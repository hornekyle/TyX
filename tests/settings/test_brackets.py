"""Validate and persist selected-text bracket preferences."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
import pytest
from tyx.settings.brackets import DEFAULT_BRACKET_PAIRS, validate_bracket_pairs
from tyx.settings.preferences import Preferences


def test_bracket_defaults_and_round_trip(tmp_path: Path) -> None:
	prefs=Preferences(tmp_path/'prefs.json');assert prefs.bracket_pairs==DEFAULT_BRACKET_PAIRS
	prefs.update(editing=replace(prefs.snapshot().editing,bracket_pairs=('[]','**')))
	assert Preferences(prefs.path).bracket_pairs==('[]','**')
	prefs.update(editing=replace(prefs.snapshot().editing,bracket_pairs=()))
	assert Preferences(prefs.path).bracket_pairs==()


@pytest.mark.parametrize('value',[['('],['abc'],['()','(]'],['a '],['\n)'],'()'])
def test_invalid_bracket_preferences(value: object) -> None:
	with pytest.raises(ValueError):validate_bracket_pairs(value)
