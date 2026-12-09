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
