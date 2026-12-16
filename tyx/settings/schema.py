"""Typed settings groups exchanged between preferences and GUI controllers."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field, fields
from collections.abc import Mapping
from typing import cast
from tyx.settings.brackets import DEFAULT_BRACKET_PAIRS


@dataclass(frozen=True)
class AppearanceSettings:
	toolbar_display: str
	toolbar_visible: bool
	theme: str
	editor_background: str
	editor_colors: dict[str, str]
	editor_fonts: dict[str, dict[str, int | str]]

@dataclass(frozen=True)
class EditingSettings:
	inline_commands: tuple[str, ...]
	tab_width: float
	shortcuts: dict[str, str]
	bracket_pairs: tuple[str,...] = DEFAULT_BRACKET_PAIRS

@dataclass(frozen=True)
class BuildSettings:
	build_command: str
	build_directory: str
	preview_root: str
	render_figures: bool
	render_inline_commands: bool
	render_threads: int
	build_method: str = 'shell'
	build_configurations: dict[str,dict[str,object]] = field(default_factory=dict)
	active_build_configuration: str = ''
	archive_typst_arguments: str = ''

@dataclass(frozen=True)
class WorkspaceSettings:
	default_zoom: int
	docks: dict[str, str]
	dock_edges: dict[str, str]
	dock_sizes: dict[str, int]
	dock_geometry: dict[str, str]
	recent_file_limit: int
	recent_files: list[str]
	toolbar_layout: dict[str,dict[str,str|int]] = field(default_factory=dict)
	toolbars_locked: bool = False
	view_layout: dict[str,object] = field(default_factory=dict)
	dock_order: list[str] = field(default_factory=list)

@dataclass(frozen=True)
class SpellingSettings:
	spell_enabled: bool
	spell_language: str


SETTINGS_FIELDS = tuple(item.name for group in (AppearanceSettings, EditingSettings, BuildSettings, WorkspaceSettings, SpellingSettings) for item in fields(group))

@dataclass(frozen=True)
class SettingsSnapshot:
	appearance: AppearanceSettings
	editing: EditingSettings
	build: BuildSettings
	workspace: WorkspaceSettings
	spelling: SpellingSettings

	def to_flat(self) -> dict[str, object]:
		"""Flatten typed settings groups into their storage key-value mapping.

		Returns
		-------
		dict[str, object]
			Storage keys mapped to values from all typed settings groups.
		"""
		return {key: value for group in asdict(self).values() for key, value in group.items()}

	@classmethod
	def from_flat(cls, values: Mapping[str, object]) -> SettingsSnapshot:
		"""Construct typed settings groups from a complete flat mapping.

		Parameters
		----------
		values : Mapping[str, object]
			Values supplied for validation, lookup or assignment.

		Returns
		-------
		SettingsSnapshot
			Complete typed settings snapshot containing the resulting values.
		"""
		return cls(
			appearance=AppearanceSettings(
				toolbar_display=cast(str, values['toolbar_display']),
				toolbar_visible=cast(bool, values['toolbar_visible']),
				theme=cast(str, values['theme']),
				editor_background=cast(str, values['editor_background']),
				editor_colors=cast(dict[str, str], values['editor_colors']),
				editor_fonts=cast(dict[str, dict[str, int | str]], values['editor_fonts']),
			),
			editing=EditingSettings(
				inline_commands=cast(tuple[str, ...], values['inline_commands']),
				tab_width=cast(float, values['tab_width']),
				shortcuts=cast(dict[str, str], values['shortcuts']),
				bracket_pairs=cast(tuple[str,...], values.get('bracket_pairs',DEFAULT_BRACKET_PAIRS)),
			),
			build=BuildSettings(
				build_command=cast(str, values['build_command']),
				build_directory=cast(str, values['build_directory']),
				preview_root=cast(str, values['preview_root']),
				render_figures=cast(bool, values['render_figures']),
				render_inline_commands=cast(bool, values['render_inline_commands']),
				render_threads=cast(int, values['render_threads']),
				build_method=cast(str,values.get('build_method','shell')),
				build_configurations=cast(dict[str,dict[str,object]],values.get('build_configurations',{})),
				active_build_configuration=cast(str,values.get('active_build_configuration','')),
				archive_typst_arguments=cast(str,values.get('archive_typst_arguments','')),
			),
			workspace=WorkspaceSettings(
				default_zoom=cast(int, values['default_zoom']),
				docks=cast(dict[str, str], values['docks']),
				dock_edges=cast(dict[str, str], values['dock_edges']),
				dock_sizes=cast(dict[str, int], values['dock_sizes']),
				dock_geometry=cast(dict[str, str], values['dock_geometry']),
				recent_file_limit=cast(int, values['recent_file_limit']),
				recent_files=cast(list[str], values['recent_files']),
				toolbar_layout=cast(dict[str,dict[str,str|int]],values.get('toolbar_layout',{})),
				toolbars_locked=cast(bool,values.get('toolbars_locked',False)),
				view_layout=cast(dict[str,object],values.get('view_layout',{})),
				dock_order=cast(list[str],values.get('dock_order',[])),
			),
			spelling=SpellingSettings(
				spell_enabled=cast(bool, values['spell_enabled']),
				spell_language=cast(str, values['spell_language']),
			),
		)
