"""Default editor colors come from the shared chooser palette."""
from __future__ import annotations
from pathlib import Path
from tyx.settings.color_sequence import PALETTE_VARIANTS
from tyx.settings.colors import DEFAULT_COLORS
from tyx.settings.preferences import Preferences


def test_all_defaults_are_available_as_chooser_swatches() -> None:
	"""Verify all defaults are available as chooser swatches."""
	available={color for variants in PALETTE_VARIANTS.values() for color in variants}
	assert set(DEFAULT_COLORS.values())<=available
	light=PALETTE_VARIANTS['Parchment'][1];dark=PALETTE_VARIANTS['Parchment'][2]
	for role in ('background','folded_background','equation_background','display_equation_background','selection_foreground'):
		assert DEFAULT_COLORS[role]==light
	for role in ('border','focus_border','folded_border','inline_equation_border','display_equation_border'):
		assert DEFAULT_COLORS[role]==dark


def test_fresh_preferences_use_the_same_background_and_preserve_custom_choices(tmp_path: Path) -> None:
	"""Verify fresh settings use the same background and preserve custom choices.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';prefs=Preferences(path)
	assert prefs.editor_colors==DEFAULT_COLORS
	assert prefs.editor_background==PALETTE_VARIANTS['Parchment'][1]
	prefs.save(editor_colors={'background':'#123456','border':'#654321','equation_background':'#ffffff'})
	loaded=Preferences(path)
	assert loaded.editor_background=='#123456' and loaded.editor_colors['border']=='#654321'
	assert loaded.editor_colors['equation_background']=='#ffffff'
