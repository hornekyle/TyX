from __future__ import annotations
from typing import Any


import pytest

from tyx.core.content_layout import ContentLayout


@pytest.mark.parametrize('source,display', [
	('\n\tCaption line\n\tSecond line\n', 'Caption line\nSecond line'),
	('\n    #rect()\n    #block[\n        text\n    ]\n  ', '#rect()\n#block[\n    text\n]'),
	('\tCaption', 'Caption'),
	('Inline first\n\tNext line\n', 'Inline first\nNext line'),
	('', ''),
])
def test_clean_display_and_exact_unchanged_round_trip(source: str, display: Any) -> None:
	"""Verify clean display and exact unchanged round trip.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	display : object
		Test case display supplied to this regression check.
	"""
	layout = ContentLayout(source)
	assert layout.text == display
	assert layout.serialize(display) == source


def test_restore_indentation_on_changed_and_inserted_lines() -> None:
	"""Verify restore indentation on changed and inserted lines."""
	layout = ContentLayout('\n\t#rect()\n\t#block[\n\t\ttext\n\t]\n')
	changed = layout.text.replace('text', 'changed').replace('#rect()', '#circle()\n#rect()')
	assert layout.serialize(changed) == '\n\t#circle()\n\t#rect()\n\t#block[\n\t\tchanged\n\t]\n'


def test_inline_first_line_keeps_inline_layout() -> None:
	"""Verify inline first line keeps inline layout."""
	layout = ContentLayout('First\n\tSecond\n\tThird')
	assert layout.serialize('Changed\nSecond\nAdded\nThird') == 'Changed\n\tSecond\n\tAdded\n\tThird'
