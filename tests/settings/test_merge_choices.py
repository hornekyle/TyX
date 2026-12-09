"""Verify structured merge choices preserve all source alternatives.

Structured merge alternatives reconstruct source and keep the existing
merge rules.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
import random
from tyx.core.merge import merge_parts, merge_text
from tyx.settings.preferences import Preferences
from tyx.ui.editor.colors import DEFAULT_COLORS
from tyx.settings.color_sequence import TAB10, tint


def test_merge_parts_reconstruct_versions_and_preserve_automatic_results() -> None:
	"""Verify merge parts reconstruct versions and preserve automatic results."""
	rng=random.Random(104)
	for _ in range(500):
		def text() -> Any:
			"""Return the text for the merge choices.

			Returns
			-------
			object
				The text for the merge choices.
			"""
			return ''.join(rng.choice(('a\n','b\n','shared\n','')) for _ in range(rng.randrange(8)))+rng.choice(('','tail'))
		base,mine,disk=text(),text(),text();parts=merge_parts(base,mine,disk)
		assert ''.join(part.base for part in parts)==base
		assert ''.join(part.editor for part in parts)==mine
		assert ''.join(part.disk for part in parts)==disk
		assert (''.join(part.result for part in parts),sum(part.conflicts for part in parts))==merge_text(base,mine,disk)


def test_adjacent_changes_are_one_region_and_separate_changes_have_common_source() -> None:
	"""Verify adjacent changes are one region."""
	parts=merge_parts('a\nb\n','A\nb\n','a\nB\n')
	assert len(parts)==1 and parts[0].result=='A\nB\n'
	parts=merge_parts('a\ncommon\nb\n','A\ncommon\nB\n','x\ncommon\ny\n')
	assert len(parts)==3 and parts[1].editor==parts[1].disk=='common\n'


def test_strengthened_colors_upgrade_old_defaults_once_and_preserve_custom_values(tmp_path: Path) -> None:
	"""Verify strengthened colors upgrade old defaults once.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'prefs.json'
	old={'merge_editor_background':tint(TAB10['blue']),'merge_disk_background':tint(TAB10['orange'])}
	path.write_text(json.dumps({'editor_colors':old}))
	prefs=Preferences(path)
	assert prefs.editor_colors['merge_editor_background']==DEFAULT_COLORS['merge_editor_background']!=old['merge_editor_background']
	assert prefs.editor_colors['merge_disk_background']==DEFAULT_COLORS['merge_disk_background']!=old['merge_disk_background']
	prefs.save(editor_colors={'merge_editor_background':'#123456'})
	assert Preferences(path).editor_colors['merge_editor_background']=='#123456'
	# An explicit later choice of a pastel remains available.
	prefs.save(editor_colors=old)
	assert Preferences(path).editor_colors['merge_editor_background']==old['merge_editor_background']
