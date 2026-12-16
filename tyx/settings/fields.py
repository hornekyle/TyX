"""Shared normalization rules for independent saved preference fields."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from tyx.settings.brackets import DEFAULT_BRACKET_PAIRS, validate_bracket_pairs
from tyx.settings.docks import validate_sizes, validate_geometries, validate_view_layout, validate_dock_order
from tyx.settings.fonts import validate_fonts
from tyx.settings.keybindings import validate_shortcuts
from tyx.settings.recent import DEFAULT_RECENT_FILE_LIMIT, validate_recent_file_limit
from tyx.settings.rendering import DEFAULT_RENDER_THREADS, validate_render_threads
from tyx.settings.tabs import DEFAULT_TAB_WIDTH, validate_tab_width
from tyx.settings.toolbars import toolbar_layout


@dataclass(frozen=True)
class FieldRule:
	"""Associate a normalizer with its stored default and update policy."""

	validate: Callable[[Any], Any]
	default: Any
	none_keeps_current: bool = True

	def load(self, data: dict[str, object], name: str) -> Any:
		"""Normalize a saved field, falling back after invalid saved values.

		Parameters
		----------
		data : dict of str to object
			Stored settings before normalization.
		name : str
			Storage key for this rule.

		Returns
		-------
		object
			Normalized stored value or independently normalized default.
		"""
		try:
			return self.validate(data.get(name, self.default))
		except ValueError:
			return self.validate(self.default)


FIELD_RULES = {
	'bracket_pairs': FieldRule(validate_bracket_pairs, DEFAULT_BRACKET_PAIRS, False),
	'tab_width': FieldRule(validate_tab_width, DEFAULT_TAB_WIDTH),
	'recent_file_limit': FieldRule(validate_recent_file_limit, DEFAULT_RECENT_FILE_LIMIT),
	'editor_fonts': FieldRule(validate_fonts, {}),
	'render_threads': FieldRule(validate_render_threads, DEFAULT_RENDER_THREADS),
	'shortcuts': FieldRule(validate_shortcuts, {}),
	'toolbar_layout': FieldRule(toolbar_layout, {}, False),
	'dock_sizes': FieldRule(validate_sizes, {}),
	'dock_geometry': FieldRule(validate_geometries, {}),
	'view_layout': FieldRule(validate_view_layout, {}),
	'dock_order': FieldRule(validate_dock_order, []),
}
