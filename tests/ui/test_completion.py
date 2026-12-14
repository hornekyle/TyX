"""Symbol data and cursor-prefix behavior, independent of Tk."""
from __future__ import annotations

from tyx.ui.editor.completion import command_before_cursor, matching_symbols, symbols


def test_command_prefix_and_escaping() -> None:
	"""Verify command prefix and escaping."""
	assert command_before_cursor("\\") is None
	assert command_before_cursor("$ \\a") == "\\a"
	assert command_before_cursor("$ \\alpha ") is None
	assert command_before_cursor("\\\\alpha") is None
	assert command_before_cursor("\\\\\\alpha") == "\\alpha"
	assert command_before_cursor("$ \\^2") == "\\^2"


def test_broad_symbol_data_and_progressive_filter() -> None:
	"""Verify broad symbol data and progressive filter."""
	table = symbols()
	assert len(table) > 2500
	for name, value in {"\\alpha": "α", "\\Gamma": "Γ", "\\rightarrow": "→", "\\infty": "∞", "\\bfA": "𝐀", "\\^2": "²", "\\hat": "̂"}.items():
		assert table[name] == value
	a, al, alpha = (matching_symbols(prefix) for prefix in ("\\a", "\\al", "\\alpha"))
	assert set(alpha) <= set(al) < set(a)
	assert ("\\alpha", "α") in alpha
	assert ("\\Alpha", "Α") not in a
	assert matching_symbols("\\unknowncommand") == ()


def test_typst_emoji_names_and_prefix_boundaries() -> None:
	"""Use Typst names and suppress accidental URL or reference completion."""
	from tyx.ui.editor.completion import emoji_before_cursor, emoji_symbols
	table = emoji_symbols()
	assert len(table) > 1400
	assert table[':face'] == table[':face.grin'] == '😀'
	assert table[':face.smile'] == '😄'
	assert table[':heart'] == '❤️'
	assert table[':arrow'] == '↙️'
	assert ':smile' not in table and ':smiling_face' not in table
	for prefix in (':face', ':face.', 'Text :face.sm', '(:face.grin'):
		assert emoji_before_cursor(prefix) == prefix[prefix.rfind(':'):]
	for source in (':', r'\:face', 'https://face', '12:30', '@label:face', 'name:face', ':face '):
		assert emoji_before_cursor(source) is None


def test_emoji_catalog_matches_typst_symbols() -> None:
	"""Check every bundled emoji name and Unicode value against Typst."""
	import json
	import typst
	from tyx.ui.editor.completion import emoji_symbols
	table = emoji_symbols()
	source = '#metadata(('+','.join(json.dumps(key[1:])+':str(emoji.'+key[1:]+')' for key in table)+'))'
	result = json.loads(typst.query(source.encode(), 'metadata'))[0]['value']
	assert {':'+key: value for key, value in result.items()} == table
