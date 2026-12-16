"""Validate preference updates before any settings are persisted."""
from __future__ import annotations

from typing import Any

from tyx.core.commands import normalize_commands
from tyx.settings.build_configurations import configuration_update
from tyx.settings.colors import valid_color, validate_colors
from tyx.settings.defaults import MODES, DEFAULT_DOCKS, DOCK_POSITIONS
from tyx.settings.fields import FIELD_RULES
from tyx.settings.recent import normalize_recent_files
from tyx.settings.schema import SettingsSnapshot
from tyx.settings.docks import reconcile_view_layout
from tyx.settings.zoom import normalize_zoom, MIN_ZOOM, MAX_ZOOM


def _appearance_update(current: dict[str, Any], overrides: dict[str, object]) -> dict[str, Any]:
	"""Validate toolbar presentation and coupled background/color settings.

	Parameters
	----------
	current : dict of str to object
		Current flattened settings.
	overrides : dict of str to object
		Requested changes, with omitted values retained.

	Returns
	-------
	dict of str to object
		Normalized toolbar and color values.
	"""
	mode = overrides.get('mode')
	mode = current['toolbar_display'] if mode is None else mode
	if mode not in MODES:
		raise ValueError('Unknown toolbar display mode.')
	requested = overrides.get('editor_colors')
	if requested is not None:
		validate_colors(requested)
	colors = validate_colors(current['editor_colors'] if requested is None else {**current['editor_colors'], **requested})
	color = overrides.get('editor_background')
	color = colors['background'] if color is None else color
	if not valid_color(color):
		raise ValueError('Editor background must be a six-digit hexadecimal color.')
	colors['background'] = color.lower()
	return dict(toolbar_display=mode, editor_background=colors['background'], editor_colors=colors)


def _validate_workspace(values: dict[str, Any], current: dict[str, Any]) -> None:
	"""Validate panel placement, zoom and dependent recent-file settings.

	Parameters
	----------
	values : dict of str to object
		Merged update to normalize in place.
	current : dict of str to object
		Prior panel placement used for partial updates.
	"""
	zoom = values['default_zoom']
	if isinstance(zoom, bool) or not isinstance(zoom, (int, float)) or not MIN_ZOOM <= zoom <= MAX_ZOOM or normalize_zoom(zoom) != zoom:
		raise ValueError('Default zoom must be a multiple of 10 between 30 and 400 percent.')
	values['default_zoom'] = int(zoom)
	positions = values['docks']
	if set(positions) - DEFAULT_DOCKS.keys() or any(position not in DOCK_POSITIONS for position in positions.values()):
		raise ValueError('Choose a valid dock position for each panel.')
	values['docks'] = {**current['docks'], **positions}
	values['view_layout']=reconcile_view_layout(values['view_layout'],values['docks'])
	edges = values['dock_edges']
	if not isinstance(edges, dict) or set(edges) - DEFAULT_DOCKS.keys() or any(edge not in ('left', 'right', 'top', 'bottom') for edge in edges.values()):
		raise ValueError('Choose a valid panel edge.')
	values['dock_edges'] = {**current['dock_edges'], **edges}
	if not isinstance(values['toolbars_locked'], bool):
		raise ValueError('Toolbar lock must be a boolean.')
	values['recent_files'] = normalize_recent_files(values['recent_files'], values['recent_file_limit'])


def validate_update(snapshot: SettingsSnapshot, overrides: dict[str, object]) -> dict[str, object]:
	"""Normalize a preference update without mutating its prior snapshot.

	Parameters
	----------
	snapshot : SettingsSnapshot
		Current immutable settings snapshot.
	overrides : dict of str to object
		Requested changes to the saved settings.

	Returns
	-------
	dict of str to object
		Validated values ready for persistence.
	"""
	current = snapshot.to_flat()
	values = {name: overrides[name] if overrides.get(name) is not None else value for name, value in current.items()}
	for name, rule in FIELD_RULES.items():
		value = values[name] if rule.none_keeps_current else overrides.get(name, current[name])
		values[name] = rule.validate(value)
	values.update(_appearance_update(current, overrides))
	values['inline_commands'] = normalize_commands(values['inline_commands'])
	for name in ('render_figures', 'render_inline_commands'):
		if not isinstance(values[name], bool):
			raise ValueError('Rendering options must be enabled or disabled.')
	if not all(isinstance(values[key], str) for key in ('theme', 'build_command', 'build_directory', 'preview_root')):
		raise ValueError('Theme, build command, build directory and preview root must be text.')
	for name in ('toolbar_visible', 'spell_enabled'):
		values[name] = bool(values[name])
	if not isinstance(values['spell_language'], str):
		raise ValueError('Choose a dictionary language.')
	# An explicit None remains invalid for this setting, unlike save() fields.
	values['toolbars_locked'] = overrides.get('toolbars_locked', current['toolbars_locked'])
	_validate_workspace(values, current)
	values.update(configuration_update(current, overrides, values))
	values.update(tab_width_unit='em', bracket_defaults_version=1, panel_shortcut_defaults_version=1, shortcut_defaults_version=1, comparison_colors_version=1)
	return values
