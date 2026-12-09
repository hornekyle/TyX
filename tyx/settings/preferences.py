"""Small per-user application preferences, separate from document source."""
from __future__ import annotations
from dataclasses import replace
from tyx.settings.schema import AppearanceSettings, EditingSettings, BuildSettings, WorkspaceSettings, SpellingSettings, SettingsSnapshot
from tyx.settings.brackets import DEFAULT_BRACKET_PAIRS, validate_bracket_pairs
from tyx.settings.configuration_files import ConfigurationStore, ConfigurationFile, configuration_files
from tyx.settings.toolbars import toolbar_layout
from tyx.settings.migrations import migrate_settings
from tyx.settings.validation import validate_update
from tyx.settings.defaults import MODES, DOCK_POSITIONS, DEFAULT_DOCKS, DEFAULT_EDITOR_BACKGROUND
from tyx.settings.recent import DEFAULT_RECENT_FILE_LIMIT, MAX_RECENT_FILE_LIMIT, validate_recent_file_limit, normalize_recent_files
from typing import Iterable


import json
import os
import re
from pathlib import Path
import sys
import tempfile

from tyx.settings.build_configurations import load_configurations
from tyx.settings.rendering import DEFAULT_RENDER_THREADS, validate_render_threads
from tyx.core.commands import normalize_commands
from tyx.settings.docks import validate_sizes, validate_geometries
from tyx.settings.fonts import validate_fonts
from tyx.settings.tabs import DEFAULT_TAB_WIDTH, validate_tab_width
from tyx.settings.colors import DEFAULT_COLORS, valid_color, validate_colors
from tyx.settings.keybindings import validate_shortcuts, key_spec
from tyx.settings.zoom import normalize_zoom, MIN_ZOOM, MAX_ZOOM


DEFAULT_RECENT_FILE_LIMIT = 10
MAX_RECENT_FILE_LIMIT = 100


class Preferences:
	"""Load and atomically save user interface preferences.

	Parameters
	----------
	path : pathlib.Path, optional
		Override the normal per-user settings file, useful in tests.
	"""

	MODES = MODES
	DOCK_POSITIONS = DOCK_POSITIONS
	DEFAULT_DOCKS = DEFAULT_DOCKS
	DEFAULT_EDITOR_BACKGROUND = DEFAULT_EDITOR_BACKGROUND

	def __init__(self, path: Path | None=None) -> None:
		"""Initialize the preferences.

		Parameters
		----------
		path : Path | None, optional
			Filesystem path of the file or directory being processed.
		"""
		if path is None:
			if os.environ.get("TYX_CONFIG_DIR"):
				folder = Path(os.environ["TYX_CONFIG_DIR"])
			elif sys.platform == "win32":
				folder = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "TyX"
			elif sys.platform == "darwin":
				folder = Path.home() / "Library" / "Application Support" / "TyX"
			else:
				folder = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "tyx"
			path = folder / "preferences.json"
		self.path = Path(path)
		self.store = ConfigurationStore(self.path)
		self._load(migrate_settings(self.store.read()))

	def _load(self, data: dict[str,object]) -> None:
		"""Decode validated defaults and saved values into preference fields.

		Parameters
		----------
		data : dict[str, object]
			Input payload to inspect or transform.
		"""
		try:self.bracket_pairs=validate_bracket_pairs(data.get('bracket_pairs',DEFAULT_BRACKET_PAIRS))
		except ValueError:self.bracket_pairs=DEFAULT_BRACKET_PAIRS
		try:
			width = data.get("tab_width", DEFAULT_TAB_WIDTH)
			# Older versions stored whole space counts. Approximate two spaces per em
			# once; future saves explicitly record the unit.
			self.tab_width = validate_tab_width(width)
		except ValueError: self.tab_width = DEFAULT_TAB_WIDTH
		try: self.recent_file_limit = validate_recent_file_limit(data.get('recent_file_limit', DEFAULT_RECENT_FILE_LIMIT))
		except ValueError: self.recent_file_limit = DEFAULT_RECENT_FILE_LIMIT
		self.recent_files = normalize_recent_files(data.get('recent_files', []), self.recent_file_limit)
		mode = data.get("toolbar_display")
		self.toolbar_display = mode if mode in self.MODES else "both"
		self.toolbar_visible = data.get("toolbar_visible", True) if isinstance(data.get("toolbar_visible", True), bool) else True
		color = data.get("editor_background")
		self.editor_background = color.lower() if self.valid_background(color) else self.DEFAULT_EDITOR_BACKGROUND
		try: self.editor_fonts = validate_fonts(data.get("editor_fonts", {}))
		except ValueError: self.editor_fonts = validate_fonts({})
		stored_colors = data.get('editor_colors', {})
		stored_colors = stored_colors if isinstance(stored_colors, dict) else {}
		self.editor_colors = {key: stored_colors[key].lower() if valid_color(stored_colors.get(key)) else default for key, default in DEFAULT_COLORS.items()}
		if not valid_color(stored_colors.get('background')): self.editor_colors['background'] = self.editor_background
		self.editor_background = self.editor_colors['background']
		try:
			self.inline_commands = normalize_commands(data.get("inline_commands", []))
		except ValueError:
			self.inline_commands = ()

		self.theme = data.get("theme", "TyX") if isinstance(data.get("theme", "TyX"), str) else "TyX"
		try: self.render_threads = validate_render_threads(data.get('render_threads', DEFAULT_RENDER_THREADS))
		except ValueError: self.render_threads = DEFAULT_RENDER_THREADS
		self.build_command = data.get("build_command", "") if isinstance(data.get("build_command", ""), str) else ""
		self.build_directory = data.get("build_directory", ".") if isinstance(data.get("build_directory", "."), str) else "."
		# Preserve 0.20.18's preview location once; subsequent build changes are independent.
		preview_root = data.get('preview_root', self.build_directory)
		self.preview_root = preview_root if isinstance(preview_root, str) else '.'
		for name in ('render_figures', 'render_inline_commands'):
			value = data.get(name, True)
			setattr(self, name, value if isinstance(value, bool) else True)
		build_values={name:getattr(self,name) for name in ('build_command','build_directory','preview_root','render_figures','render_inline_commands','render_threads')}
		build_values.update({key:data[key] for key in ('build_configurations','active_build_configuration','build_method') if key in data})
		if 'build_configurations' not in data and not any(key in data for key in ('build_command','build_directory','render_figures','render_inline_commands','render_threads','build_method')):build_values['build_configurations']={}
		self.build_method=build_values.get('build_method') if build_values.get('build_method') in ('shell','typst') else 'shell'
		self.build_configurations,self.active_build_configuration=load_configurations(build_values)
		for key,value in self.build_configurations.get(self.active_build_configuration,{}).items():setattr(self,key,value)
		zoom = data.get("default_zoom", 100)
		self.default_zoom = normalize_zoom(zoom) if isinstance(zoom, (int, float)) and not isinstance(zoom, bool) else 100
		self.spell_enabled = data.get("spell_enabled", True) is True
		self.spell_language = data.get("spell_language", "") if isinstance(data.get("spell_language", ""), str) else ""
		try:
			shortcuts = data.get('shortcuts', {})
			# Older saves wrote every default, including the previously unbound
			# inline-math action. Upgrade that default once, respecting other uses
			# of Ctrl+M and preserving explicit unbinding in subsequent versions.
			self.shortcuts = validate_shortcuts(shortcuts)
		except ValueError: self.shortcuts = validate_shortcuts({})
		try:self.toolbar_layout=toolbar_layout(data.get('toolbar_layout',{}))
		except ValueError:self.toolbar_layout=toolbar_layout({})
		self.toolbars_locked=data.get('toolbars_locked',False) is True
		positions = data.get("docks", {})
		positions = positions if isinstance(positions, dict) else {}
		self.docks = {name: positions.get(name, default) if positions.get(name, default) in self.DOCK_POSITIONS else default for name, default in self.DEFAULT_DOCKS.items()}
		edges = data.get('dock_edges', {})
		edges = edges if isinstance(edges, dict) else {}
		self.dock_edges = {}
		for name,position in self.docks.items():
			default = position if position in ('left','right','top','bottom') else self.DEFAULT_DOCKS[name]
			if default not in ('left','right','top','bottom'):default = 'left' if name=='archive' else 'bottom'
			self.dock_edges[name] = edges.get(name) if edges.get(name) in ('left','right','top','bottom') else default

		try:self.dock_sizes = validate_sizes(data.get('dock_sizes',{}))
		except ValueError:self.dock_sizes=validate_sizes({})
		try:self.dock_geometry = validate_geometries(data.get('dock_geometry',{}))
		except ValueError:self.dock_geometry={}

	@classmethod
	def defaults(cls) -> SettingsSnapshot:
		"""Create a fresh configuration snapshot without reading or writing files.

		Returns
		-------
		SettingsSnapshot
			Initial application settings with no named builds or inline commands.
		"""
		preferences=cls.__new__(cls)
		preferences._load(migrate_settings({}))
		return preferences.snapshot()

	def configuration_files(self) -> tuple[ConfigurationFile,...]:
		"""List the category files belonging to this preferences location.

		Returns
		-------
		tuple[ConfigurationFile, ...]
			Ordered configuration-file descriptions for this settings
			directory.
		"""
		return configuration_files(self.path)

	@staticmethod
	def valid_background(color: str | None) -> bool:
		"""Report whether a value is a valid hexadecimal background color.

		Parameters
		----------
		color : str | None
			Color assigned to the requested display role.

		Returns
		-------
		bool
			Whether a value is a valid hexadecimal background color.
		"""
		return isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color) is not None

	def save(self, mode: str | None=None, editor_background: str | None=None, inline_commands: tuple[str, ...] | None=None, *, theme: str | None=None, build_command: str | None=None, build_directory: str | None=None, preview_root: str | None=None, render_figures: bool | None=None, render_inline_commands: bool | None=None, default_zoom: int | None=None, docks: dict[str, str] | None=None, dock_edges: dict[str, str] | None=None, spell_enabled: bool | None=None, spell_language: str | None=None, shortcuts: dict[str, str] | None=None, editor_colors: dict[str, str] | None=None, editor_fonts: dict[str, dict[str, int | str]] | None=None, tab_width: float | None=None, dock_sizes: dict[str, int] | None=None, dock_geometry: dict[str, str] | None=None, toolbar_visible: bool | None=None, recent_file_limit: int | None=None, recent_files: list[str] | None=None, render_threads: int | None=None, build_method: str | None=None, build_configurations: dict[str,dict[str,object]] | None=None, active_build_configuration: str | None=None) -> None:
		"""Validate and persist supplied preference changes as one update.

		Parameters
		----------
		mode : str | None, optional
			Selected operating or presentation mode.
		editor_background : str | None, optional
			Editor background used by this operation.
		inline_commands : tuple[str, ...] | None, optional
			Inline commands used by this operation.
		theme : str | None, optional
			Theme used by this operation.
		build_command : str | None, optional
			Build command used by this operation.
		build_directory : str | None, optional
			Build directory used by this operation.
		preview_root : str | None, optional
			Preview root used by this operation.
		render_figures : bool | None, optional
			Whether to enable render figures for this operation.
		render_inline_commands : bool | None, optional
			Whether to enable render inline commands for this operation.
		default_zoom : int | None, optional
			Default zoom used by this operation.
		docks : dict[str, str] | None, optional
			Docks used by this operation.
		dock_edges : dict[str, str] | None, optional
			Dock edges used by this operation.
		spell_enabled : bool | None, optional
			Whether to enable spell enabled for this operation.
		spell_language : str | None, optional
			Spell language used by this operation.
		shortcuts : dict[str, str] | None, optional
			Shortcuts used by this operation.
		editor_colors : dict[str, str] | None, optional
			Editor colors used by this operation.
		editor_fonts : dict[str, dict[str, int | str]] | None, optional
			Editor fonts used by this operation.
		tab_width : float | None, optional
			Tab width used by this operation.
		dock_sizes : dict[str, int] | None, optional
			Dock sizes used by this operation.
		dock_geometry : dict[str, str] | None, optional
			Dock geometry used by this operation.
		toolbar_visible : bool | None, optional
			Whether to enable toolbar visible for this operation.
		recent_file_limit : int | None, optional
			Recent file limit used by this operation.
		recent_files : list[str] | None, optional
			Recent files used by this operation.
		render_threads : int | None, optional
			Render threads used by this operation.
		build_method : str | None, optional
			Build method used by this operation.
		build_configurations : dict[str, dict[str, object]] | None, optional
			Build configurations used by this operation.
		active_build_configuration : str | None, optional
			Active build configuration used by this operation.
		"""
		updates = {name: value for name, value in locals().items() if name != 'self'}
		self._write_updates(updates)

	def snapshot(self) -> SettingsSnapshot:
		"""Return an independent typed snapshot of all current preferences.

		Returns
		-------
		SettingsSnapshot
			Independent typed snapshot of appearance, editing and other
			settings.
		"""
		return SettingsSnapshot.from_flat({
			'toolbar_display': self.toolbar_display,
			'toolbar_visible': self.toolbar_visible,
			'theme': self.theme,
			'editor_background': self.editor_background,
			'editor_colors': self.editor_colors,
			'editor_fonts': self.editor_fonts,
			'inline_commands': self.inline_commands,
			'bracket_pairs': self.bracket_pairs,
			'tab_width': self.tab_width,
			'shortcuts': self.shortcuts,
			'build_command': self.build_command,
			'build_directory': self.build_directory,
			'preview_root': self.preview_root,
			'render_figures': self.render_figures,
			'render_inline_commands': self.render_inline_commands,
			'render_threads': self.render_threads,
			'build_method':self.build_method,
			'build_configurations':self.build_configurations,
			'active_build_configuration':self.active_build_configuration,
			'toolbar_layout':self.toolbar_layout,
			'toolbars_locked':self.toolbars_locked,
			'default_zoom': self.default_zoom,
			'docks': self.docks,
			'dock_edges': self.dock_edges,
			'dock_sizes': self.dock_sizes,
			'dock_geometry': self.dock_geometry,
			'recent_file_limit': self.recent_file_limit,
			'recent_files': self.recent_files,
			'spell_enabled': self.spell_enabled,
			'spell_language': self.spell_language,
		})

	def apply(self, snapshot: SettingsSnapshot) -> None:
		"""Validate and save a complete settings snapshot.

		Parameters
		----------
		snapshot : SettingsSnapshot
			Captured immutable state to read, compare or restore.
		"""
		updates = snapshot.to_flat()
		updates['mode'] = updates.pop('toolbar_display')
		self._write_updates(updates)

	def update(self, *, appearance: AppearanceSettings | None = None, editing: EditingSettings | None = None,
		build: BuildSettings | None = None, workspace: WorkspaceSettings | None = None,
		spelling: SpellingSettings | None = None) -> None:
		"""Apply selected typed settings groups while preserving other groups.

		Parameters
		----------
		appearance : AppearanceSettings | None, optional
			Appearance used by this operation.
		editing : EditingSettings | None, optional
			Editing used by this operation.
		build : BuildSettings | None, optional
			Build used by this operation.
		workspace : WorkspaceSettings | None, optional
			Workspace used by this operation.
		spelling : SpellingSettings | None, optional
			Spelling used by this operation.
		"""
		current = self.snapshot()
		self.apply(replace(current, appearance=appearance or current.appearance, editing=editing or current.editing,
			build=build or current.build, workspace=workspace or current.workspace, spelling=spelling or current.spelling))

	def _write_updates(self, updates: dict[str, object]) -> None:
		"""Save normalized values before changing in-memory preferences.

		Parameters
		----------
		updates : dict[str, object]
			Updates used by this operation.
		"""
		values = validate_update(self.snapshot(), updates)
		self.store.path = self.path
		self.store.write(values)
		for key, value in values.items(): setattr(self, key, value)
