"""Small per-user application preferences, separate from document source."""
from __future__ import annotations
from typing import Iterable


import json
import os
import re
from pathlib import Path
import sys
import tempfile

from tyx.settings.build_configurations import configuration_update
from tyx.settings.rendering import DEFAULT_RENDER_THREADS, validate_render_threads
from tyx.core.commands import normalize_commands
from tyx.settings.docks import validate_sizes, validate_geometries
from tyx.settings.fonts import validate_fonts
from tyx.settings.tabs import DEFAULT_TAB_WIDTH, validate_tab_width
from tyx.settings.colors import DEFAULT_COLORS, valid_color, validate_colors
from tyx.settings.keybindings import validate_shortcuts, key_spec
from tyx.settings.zoom import normalize_zoom, MIN_ZOOM, MAX_ZOOM


from types import SimpleNamespace
from tyx.settings.schema import SettingsSnapshot
from tyx.settings.toolbars import toolbar_layout
from tyx.settings.brackets import validate_bracket_pairs
from tyx.settings.defaults import MODES, DEFAULT_DOCKS, DOCK_POSITIONS
from tyx.settings.recent import validate_recent_file_limit, normalize_recent_files


def validate_update(snapshot: SettingsSnapshot, overrides: dict[str, object]) -> dict[str, object]:
	"""Normalize a preference update without mutating its prior snapshot.

	Parameters
	----------
	snapshot : SettingsSnapshot
		Captured immutable state to read, compare or restore.
	overrides : dict[str, object]
		Overrides used by this operation.

	Returns
	-------
	dict[str, object]
		Validated values with supported defaults and normalization applied.
	"""
	current = SimpleNamespace(**snapshot.to_flat(), MODES=MODES, DEFAULT_DOCKS=DEFAULT_DOCKS, DOCK_POSITIONS=DOCK_POSITIONS, valid_background=valid_color)
	mode = overrides.get('mode')
	editor_background = overrides.get('editor_background')
	inline_commands = overrides.get('inline_commands')
	theme = overrides.get('theme')
	build_command = overrides.get('build_command')
	build_directory = overrides.get('build_directory')
	preview_root = overrides.get('preview_root')
	render_figures = overrides.get('render_figures')
	render_inline_commands = overrides.get('render_inline_commands')
	default_zoom = overrides.get('default_zoom')
	docks = overrides.get('docks')
	dock_edges = overrides.get('dock_edges')
	spell_enabled = overrides.get('spell_enabled')
	spell_language = overrides.get('spell_language')
	shortcuts = overrides.get('shortcuts')
	editor_colors = overrides.get('editor_colors')
	editor_fonts = overrides.get('editor_fonts')
	tab_width = overrides.get('tab_width')
	dock_sizes = overrides.get('dock_sizes')
	dock_geometry = overrides.get('dock_geometry')
	toolbar_visible = overrides.get('toolbar_visible')
	recent_file_limit = overrides.get('recent_file_limit')
	recent_files = overrides.get('recent_files')
	render_threads = overrides.get('render_threads')
	mode = current.toolbar_display if mode is None else mode
	if editor_colors is not None: validate_colors(editor_colors)
	colors = validate_colors(current.editor_colors if editor_colors is None else {**current.editor_colors, **editor_colors})
	color = colors['background'] if editor_background is None else editor_background
	if mode not in current.MODES:
		raise ValueError("Unknown toolbar display mode.")
	if not current.valid_background(color):
		raise ValueError("Editor background must be a six-digit hexadecimal color.")
	color = color.lower()
	colors["background"] = color
	commands = normalize_commands(current.inline_commands if inline_commands is None else inline_commands)
	extra = {"theme": current.theme if theme is None else theme, "build_command": current.build_command if build_command is None else build_command, "build_directory": current.build_directory if build_directory is None else build_directory, "default_zoom": current.default_zoom if default_zoom is None else default_zoom, "docks": current.docks.copy() if docks is None else docks.copy()}
	extra['bracket_pairs']=validate_bracket_pairs(overrides.get('bracket_pairs',current.bracket_pairs))
	extra['render_threads'] = validate_render_threads(current.render_threads if render_threads is None else render_threads)
	extra['preview_root'] = current.preview_root if preview_root is None else preview_root
	edges = current.dock_edges if dock_edges is None else dock_edges
	if not isinstance(edges,dict) or set(edges)-current.DEFAULT_DOCKS.keys() or any(edge not in ('left','right','top','bottom') for edge in edges.values()):raise ValueError('Choose a valid panel edge.')
	extra['dock_edges'] = {**current.dock_edges, **edges}
	for name, value in (('render_figures', render_figures), ('render_inline_commands', render_inline_commands)):
		if value is not None and not isinstance(value, bool):raise ValueError('Rendering options must be enabled or disabled.')
		extra[name] = getattr(current, name) if value is None else value
	if not all(isinstance(extra[key], str) for key in ("theme", "build_command", "build_directory", "preview_root")):
		raise ValueError("Theme, build command, build directory and preview root must be text.")
	if isinstance(extra["default_zoom"], bool) or not isinstance(extra["default_zoom"], (int, float)) or not MIN_ZOOM <= extra["default_zoom"] <= MAX_ZOOM or normalize_zoom(extra["default_zoom"])!=extra["default_zoom"]:
		raise ValueError("Default zoom must be a multiple of 10 between 30 and 400 percent.")
	extra["default_zoom"] = int(extra["default_zoom"])
	if set(extra["docks"]) - current.DEFAULT_DOCKS.keys() or any(position not in current.DOCK_POSITIONS for position in extra["docks"].values()):
		raise ValueError("Choose a valid dock position for each panel.")
	extra["docks"] = {**current.docks, **extra["docks"]}
	extra['recent_file_limit'] = validate_recent_file_limit(current.recent_file_limit if recent_file_limit is None else recent_file_limit)
	extra['recent_files'] = normalize_recent_files(current.recent_files if recent_files is None else recent_files, extra['recent_file_limit'])
	extra['toolbar_layout']=toolbar_layout(overrides.get('toolbar_layout',current.toolbar_layout))
	locked=overrides.get('toolbars_locked',current.toolbars_locked)
	if not isinstance(locked,bool):raise ValueError('Toolbar lock must be a boolean.')
	extra['toolbars_locked']=locked
	extra['toolbar_visible']=current.toolbar_visible if toolbar_visible is None else bool(toolbar_visible)
	extra['dock_sizes']=validate_sizes(current.dock_sizes if dock_sizes is None else dock_sizes)
	extra['dock_geometry']=validate_geometries(current.dock_geometry if dock_geometry is None else dock_geometry)
	extra["tab_width_unit"] = "em"
	extra["tab_width"] = validate_tab_width(current.tab_width if tab_width is None else tab_width)
	extra["editor_colors"] = colors
	extra["editor_fonts"] = validate_fonts(current.editor_fonts if editor_fonts is None else editor_fonts)
	extra['panel_shortcut_defaults_version'] = 1
	extra['shortcut_defaults_version'] = 1
	extra['comparison_colors_version'] = 1
	extra.update(spell_enabled=current.spell_enabled if spell_enabled is None else bool(spell_enabled), spell_language=current.spell_language if spell_language is None else spell_language, shortcuts=validate_shortcuts(current.shortcuts if shortcuts is None else shortcuts))
	if not isinstance(extra["spell_language"], str): raise ValueError("Choose a dictionary language.")
	extra['build_method']=overrides.get('build_method') if overrides.get('build_method') is not None else current.build_method
	extra.update(configuration_update(snapshot.to_flat(),overrides,extra))
	return {'toolbar_display': mode, 'editor_background': color, 'inline_commands': commands, **extra}
