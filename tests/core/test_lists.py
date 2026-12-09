"""Display list indexing respects Typst markup boundaries and source offsets."""
from __future__ import annotations
from typing import Any


from tyx.core.syntax import Index


def markers(source: str) -> Any:
	"""Return the markers for the lists.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.

	Returns
	-------
	object
		The markers for the lists.
	"""
	return [source[item.marker.start:item.marker.end] for item in Index(source).list_items]


def test_nested_and_explicit_markers_keep_original_characters() -> None:
	"""Verify nested and explicit markers keep original characters."""
	source='+ One\n  + Inner\n  + Next\n+ Two\n\n+ Three\n\nPlain prose\n5. Five\n+ Six\n- Bullet\n+ Fresh'
	assert markers(source)==['+','+','+','+','+','5.','+','-','+']


def test_raw_comments_code_math_and_escaped_markers_are_not_lists() -> None:
	"""Verify raw comments code math and escaped markers are not lists."""
	source='```typ\n- Raw\n+ Raw\n/ Raw: text\n```\n/*\n- Comment\n*/\n#let x = "\n+ string\n"\n$\n+ x\n$\n\\- Escaped\nParagraph - text\n- Real'
	assert markers(source)==['-']


def test_definitions_and_content_scopes() -> None:
	"""Verify definitions and content scopes."""
	source='/ Term: Description\n/ $f: A -> B$: Math term\n/ [A: B]: Content term\n/ Not a definition\n#block[+ Separate]\n#block[+ New list]'
	index=Index(source)
	assert markers(source)==['/','/','/','+','+']
	terms=[source[item.term.start:item.term.end] for item in index.list_items if item.term]
	assert terms==['Term','$f: A -> B$','[A: B]']
	assert not Index('x: "\n- code\n"',code=True).list_items
