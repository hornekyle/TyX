"""Verify line correspondence, insertions and end-of-file changes.

Line correspondence and insertion positions preserve source and end-of-file
changes.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
from tyx.ui.dialogs.comparison import LineComparison
from tyx.settings.preferences import Preferences
from tyx.settings.color_sequence import TAB10, SEQUENCE
from tyx.ui.editor.colors import DEFAULT_COLORS


def test_gap_positions_for_insert_delete_replace_and_final_newline() -> None:
	"""Verify gap positions for insert delete replace and final newline."""
	model = LineComparison('a\nlocal\nb\n', 'a\nremote\nextra\nb\n')
	assert model.gaps == ([(3, 2, 'merge_disk_background')], [(4, 1, 'merge_editor_background')])
	assert LineComparison('', 'added\n').gaps == ([(1, 1, 'merge_disk_background')], [])
	assert LineComparison('removed', '').gaps == ([], [(1, 1, 'merge_editor_background')])
	assert LineComparison('a', 'a\n').opcodes[0][0] == 'replace'
	assert LineComparison('a\na\n', 'a\na\n').gaps == ([], [])


def test_anchor_uses_nearest_visible_common_line_in_either_direction() -> None:
	"""Verify anchor uses nearest visible common line in either direction."""
	common = ''.join(f'line {n}\n' for n in range(100))
	left = common + 'mine\n'*60 + common
	right = common + 'disk\n'*10 + common
	model = LineComparison(left, right)
	assert model.anchor(0, 145, 180, 162) == (162, 112)
	assert model.anchor(1, 105, 130, 112) == (112, 162)
	# A common line at the edge is preferable to the changed center.
	assert model.anchor(0, 90, 130, 110) == (100, 100)
	# No visible common line: continuous position through the changed hunk.
	line, other = model.anchor(0, 120, 140, 131)
	assert line == 131 and other == 106


def test_new_default_accents_and_custom_colors_persist(tmp_path: Path) -> None:
	"""Verify new default accents and custom colors persist.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	assert len(SEQUENCE) == 10 and DEFAULT_COLORS['labels'] == TAB10['purple']
	prefs = Preferences(tmp_path/'prefs.json')
	assert prefs.editor_colors['raw_inline'] == TAB10['blue']
	assert prefs.editor_colors['merge_editor_background'] != prefs.editor_colors['merge_disk_background']
	prefs.save(editor_colors={'merge_editor_background':'#abcdef', 'merge_disk_background':'#fedcba', 'raw_inline':'#0000ff'})
	prefs.save(toolbar_visible=False)
	loaded = Preferences(prefs.path)
	assert loaded.editor_colors['merge_editor_background'] == '#abcdef'
	assert loaded.editor_colors['merge_disk_background'] == '#fedcba'
	assert loaded.editor_colors['raw_inline'] == '#0000ff'


def test_ctrl_m_upgrade_preserves_custom_bindings_and_explicit_new_unbinding(tmp_path: Path) -> None:
	"""Verify ctrl m upgrade preserves custom bindings and explicit new unbinding.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path/'prefs.json'
	path.write_text(json.dumps({'shortcuts':{'inline_equation':''}}))
	prefs = Preferences(path)
	assert prefs.shortcuts['inline_equation'] == '<Control-m>'
	prefs.save(shortcuts={'inline_equation':''})
	assert Preferences(path).shortcuts['inline_equation'] == ''
	# Each legacy migration case needs its own configuration directory.
	# A prior save creates category files that override the legacy file.
	path = tmp_path/'custom'/'prefs.json'
	path.parent.mkdir()
	path.write_text(json.dumps({'shortcuts':{'inline_equation':'', 'save':'<Control-m>'}}))
	prefs = Preferences(path)
	assert prefs.shortcuts['inline_equation'] == '' and prefs.shortcuts['save'] == '<Control-m>'
	path = tmp_path/'alternate'/'prefs.json'
	path.parent.mkdir()
	path.write_text(json.dumps({'shortcuts':{'inline_equation':'<Control-i>'}}))
	assert Preferences(path).shortcuts['inline_equation'] == '<Control-i>'
