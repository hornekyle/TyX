"""One-time preferences migrations, without changing stored user choices."""
from __future__ import annotations

from tyx.settings.color_sequence import TAB10, tint
from tyx.settings.brackets import DEFAULT_BRACKET_PAIRS, LEGACY_BRACKET_PAIRS
from tyx.settings.colors import DEFAULT_COLORS
from tyx.settings.keybindings import key_spec, upgrade_panel_shortcuts
from tyx.settings.tabs import DEFAULT_TAB_WIDTH


def migrate_settings(values: dict[str, object]) -> dict[str, object]:
	"""Upgrade legacy preferences while preserving explicit user choices.

	Parameters
	----------
	values : dict[str, object]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, object]
		Mapping containing the requested or normalized values.
	"""
	data = values.copy()
	# Extend the former standard list once, retaining all custom and empty lists.
	if data.get('bracket_defaults_version') != 1 and data.get('bracket_pairs') in (LEGACY_BRACKET_PAIRS,list(LEGACY_BRACKET_PAIRS)):
		data['bracket_pairs']=DEFAULT_BRACKET_PAIRS
	data['bracket_defaults_version']=1
	if 'tab_width' in data and data.get('tab_width_unit') != 'em':
		width = data['tab_width']
		data['tab_width'] = max(1.0, width / 2) if isinstance(width, int) and not isinstance(width, bool) and 1 <= width <= 16 else DEFAULT_TAB_WIDTH
	data['tab_width_unit'] = 'em'
	if data.get('theme') == 'KDE Union': data['theme'] = 'KDE Plasma'
	if 'preview_root' not in data: data['preview_root'] = data.get('build_directory', '.')
	colors = data.get('editor_colors', {})
	if isinstance(colors,dict):
		colors=colors.copy()
		colors.setdefault('display_equation_background',colors.get('equation_background',DEFAULT_COLORS['display_equation_background']))
		colors.setdefault('inline_equation_border',colors.get('border',DEFAULT_COLORS['inline_equation_border']))
		colors.setdefault('display_equation_border',colors.get('border',DEFAULT_COLORS['display_equation_border']))
		data['editor_colors']=colors
	if isinstance(colors, dict) and data.get('comparison_colors_version') != 1:
		colors = colors.copy()
		for role, accent in (('merge_editor_background', 'blue'), ('merge_disk_background', 'orange')):
			if str(colors.get(role, '')).lower() == tint(TAB10[accent]): colors[role] = DEFAULT_COLORS[role]
		data['editor_colors'] = colors
	data['comparison_colors_version'] = 1
	shortcuts = data.get('shortcuts', {})
	if isinstance(shortcuts, dict):
		shortcuts = shortcuts.copy()
		try:
			if data.get('shortcut_defaults_version') != 1 and shortcuts.get('inline_equation', '') == '':
				occupied = any(key_spec(seq) == key_spec('<Control-m>') for name, value in shortcuts.items()
					if name != 'inline_equation' and isinstance(value, str) for seq in value.split(';') if seq.strip())
				shortcuts = {**shortcuts, 'inline_equation': ''} if occupied else {k: v for k, v in shortcuts.items() if k != 'inline_equation'}
			if data.get('panel_shortcut_defaults_version') != 1: shortcuts = upgrade_panel_shortcuts(shortcuts)
		except ValueError: pass  # The schema decoder supplies defaults for invalid bindings.
		data['shortcuts'] = shortcuts
	data['shortcut_defaults_version'] = data['panel_shortcut_defaults_version'] = 1
	return data
