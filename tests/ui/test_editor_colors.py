"""Verify editor palette migration, validation and persistence.

Editor palette migration, validation, and preservation by other
preferences.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import pytest
from tyx.settings.preferences import Preferences
from tyx.ui.editor.colors import DEFAULT_COLORS


def test_legacy_background_migrates_and_palette_persists(tmp_path: Path) -> None:
	"""Verify legacy background migrates and palette persists.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	path.write_text(json.dumps({'editor_background':'#eeddaa'}))
	prefs=Preferences(path)
	assert prefs.editor_colors['background']=='#eeddaa'
	assert prefs.editor_colors['labels']=='#9467bd'
	prefs.save(editor_colors={'labels':'#BB33CC','foreground':'#eeeeee'})
	prefs.save(mode='icons')
	loaded=Preferences(path)
	assert loaded.editor_colors['labels']=='#bb33cc'
	assert loaded.editor_colors['foreground']=='#eeeeee'
	assert loaded.editor_background=='#eeddaa'
	loaded.save(editor_background='#abcdef')
	assert Preferences(path).editor_colors['background']=='#abcdef'


def test_invalid_palette_is_rejected_without_writing(tmp_path: Path) -> None:
	"""Verify invalid palette is rejected without writing.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json')
	prefs.save()
	before=prefs.path.read_bytes()
	for values in [{'labels':'invalid'},{'unknown':'#112233'},['#112233']]:
		with pytest.raises(ValueError):prefs.save(editor_colors=values)
		assert prefs.path.read_bytes()==before
	assert prefs.editor_colors==DEFAULT_COLORS


def test_every_color_is_in_exactly_one_category() -> None:
	"""Verify every color is in exactly one category."""
	from tyx.settings.colors import COLOR_CATEGORIES, COLOR_ROLES
	roles=[role for group in COLOR_CATEGORIES.values() for role in group]
	assert len(roles)==len(set(roles)) and set(roles)==set(COLOR_ROLES)
