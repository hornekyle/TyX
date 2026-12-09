"""Migrate existing equation colors without merging distinct new settings."""
from __future__ import annotations
from dataclasses import replace
import json
from pathlib import Path
from tyx.settings.preferences import Preferences
from tyx.settings.migrations import migrate_settings


def test_old_background_and_border_are_carried_forward(tmp_path: Path) -> None:
	"""Verify old background and border are carried forward.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'prefs.json';path.write_text(json.dumps({'editor_colors':{'equation_background':'#aabbcc','border':'#123456'}}))
	prefs=Preferences(path)
	assert prefs.editor_colors['equation_background']==prefs.editor_colors['display_equation_background']=='#aabbcc'
	assert prefs.editor_colors['inline_equation_border']==prefs.editor_colors['display_equation_border']=='#123456'
	colors={**prefs.editor_colors,'display_equation_background':'#ddeeff','inline_equation_border':'#234567','display_equation_border':'#345678'}
	prefs.update(appearance=replace(prefs.snapshot().appearance,editor_colors=colors))
	assert Preferences(path).editor_colors==colors


def test_migration_preserves_explicit_distinct_colors_and_is_idempotent() -> None:
	"""Verify migration preserves explicit distinct colors and is idempotent."""
	values={'editor_colors':{'equation_background':'#aabbcc','display_equation_background':'#ddeeff','inline_equation_border':'#112233','display_equation_border':'#445566'}}
	migrated=migrate_settings(values)
	assert migrated['editor_colors']['display_equation_background']=='#ddeeff'
	assert migrated==migrate_settings(migrated)
	assert values['editor_colors']['inline_equation_border']=='#112233'
