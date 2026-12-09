"""Editor color roles, defaults and validation without widgets."""
from __future__ import annotations
import re
from tyx.settings.color_sequence import TAB10, PALETTE_VARIANTS

PARCHMENT, LIGHT_PARCHMENT, DARK_PARCHMENT = PALETTE_VARIANTS['Parchment']

COLOR_ROLES = {
	'background': ('Editor background', LIGHT_PARCHMENT),
	'foreground': ('Normal text', '#000000'),
	'cursor': ('Insertion cursor', '#000000'),
	'selection_background': ('Selection background', TAB10['blue']),
	'selection_foreground': ('Selection text', LIGHT_PARCHMENT),
	'inactive_selection_background': ('Inactive selection background', PALETTE_VARIANTS['Gray'][1]),
	'border': ('Editor border', DARK_PARCHMENT),
	'focus_border': ('Focused editor border', DARK_PARCHMENT),
	'commands': ('Typst commands', TAB10['red']),
	'comment': ('Comment', '#7f7f7f'),
	'labels': ('Labels and references', TAB10['purple']),
	'headings': ('Headings', '#000000'),
	'raw_inline': ('Inline raw text', TAB10['blue']),
	'raw_block': ('Block raw text', TAB10['blue']),
	'lists': ('List markers and definition terms', TAB10['green']),
	'spelling': ('Spelling squiggles', TAB10['red']),
	'gutter_background': ('Line number margin', PARCHMENT),
	'gutter_foreground': ('Line numbers', PALETTE_VARIANTS['Gray'][2]),
	'folded_background': ('Folded block background', LIGHT_PARCHMENT),
	'folded_foreground': ('Folded block text', '#000000'),
	'folded_border': ('Folded border and divider', DARK_PARCHMENT),
	'folded_indicator': ('Folded command indicator', PALETTE_VARIANTS['Gray'][2]),
	'equation_background': ('Inline equation background', LIGHT_PARCHMENT),
	'display_equation_background': ('Display equation background', LIGHT_PARCHMENT),
	'inline_equation_border': ('Inline equation border', DARK_PARCHMENT),
	'display_equation_border': ('Display equation border', DARK_PARCHMENT),
	'equation_foreground': ('Equation image text', '#000000'),
	'help_code_background': ('Help code background', PARCHMENT),
	'help_link': ('Help links', TAB10['blue']),
	'merge_editor_background': ('Comparison: editor-only lines', PALETTE_VARIANTS['Blue'][1]),
	'merge_disk_background': ('Comparison: disk-only lines', PALETTE_VARIANTS['Orange'][1]),
}

DEFAULT_COLORS = {key: value[1] for key, value in COLOR_ROLES.items()}

TAG_COLORS = {'comment': 'comment', 'typst_command': 'commands', 'typst_label': 'labels', 'heading': 'headings', 'list_marker': 'lists', 'definition_term': 'lists', 'h1': 'headings', 'h2': 'headings', 'h3': 'headings', 'raw_inline': 'raw_inline', 'raw_block': 'raw_block'}

def valid_color(value: str | None) -> bool:
	"""Report whether a value is a six-digit hexadecimal editor color.

	Parameters
	----------
	value : str | None
		Candidate hexadecimal color value.

	Returns
	-------
	bool
		Whether a value is a six-digit hexadecimal editor color.
	"""
	return isinstance(value, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', value) is not None

def validate_colors(values: dict[str, str]) -> dict[str, str]:
	"""Validate palette roles and fill omitted colors from the defaults.

	Parameters
	----------
	values : dict[str, str]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, str]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values, dict) or set(values)-DEFAULT_COLORS.keys():
		raise ValueError('Unknown editor color setting.')
	result = {**DEFAULT_COLORS, **values}
	for key, value in result.items():
		if not valid_color(value):
			raise ValueError(f'{COLOR_ROLES[key][0]} must be a six-digit hexadecimal color (#rrggbb).')
	return {key: value.lower() for key, value in result.items()}

COLOR_CATEGORIES = {
	'Editor': ('background','foreground','cursor','border','focus_border'),
	'Selection': ('selection_background','selection_foreground','inactive_selection_background'),
	'Text and markup': ('headings','commands','labels','lists','comment','raw_inline','raw_block'),
	'Equations': ('equation_background','display_equation_background','equation_foreground','inline_equation_border','display_equation_border'),
	'Inline elements': ('folded_background','folded_foreground','folded_border','folded_indicator'),
	'Line numbers': ('gutter_background','gutter_foreground'),
	'Spelling': ('spelling',),
	'Help': ('help_code_background','help_link'),
	'Comparison': ('merge_editor_background','merge_disk_background'),
}
