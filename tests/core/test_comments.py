"""Comment ranges survive code/markup nesting without leaking into literals."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import pytest
from tyx.core.syntax import Index
from tyx.core.document import Document
from tyx.settings.preferences import Preferences


@pytest.mark.parametrize('source,expected',[
	('// line\nAfter',['// line']),
	('Text /* block */ after',['/* block */']),
	('/* outer /* nested */ end */',['/* outer /* nested */ end */']),
	('/* unclosed\ncomment',['/* unclosed\ncomment']),
	('#let a = 1 // line\nText',['// line']),
	('#set text(/* argument */ size: 12pt)',['/* argument */']),
	('#for x /* header */ in (1,) { /* body */ [#x] }',['/* header */','/* body */']),
	('#figure(/* lead */ caption: [/* caption */Text] /* trail */)[/* body */Text]', ['/* lead */','/* caption */','/* trail */','/* body */']),
	('#note(/* args */ title:"Title")[/* body */Text]', ['/* args */','/* body */']),
	('$ x + /* math */ y $',['/* math */']),
	('$ x + /* unfinished math */',['/* unfinished math */']),
	('"Ordinary markup quotes // still comment\nText',['// still comment']),
	('#let text = "// not a comment /* either */"',[]),
	('`// raw /* literal */`\n```typst\n// raw block\n```',[]),
	('https://example.org/a//b\n// real',['// real']),
	('#emph[https://example.org/a//b]\n/* real */',['/* real */']),
	('#figure(caption:[https://example.org/a//b])[Body]\n// real',['// real']),
])
def test_comment_ranges(source: str,expected: Any) -> None:
	"""Verify comment ranges.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	expected : object
		Test case expected supplied to this regression check.
	"""
	index=Index(source,inline_commands=['note'])
	assert [source[s.start:s.end] for s in index.comments]==expected


def test_code_fields_and_prose_edits_shift_comments() -> None:
	"""Verify code fields and prose edits shift comments."""
	source='value: "// literal", /* true */ other: 1'
	assert [source[s.start:s.end] for s in Index(source,code=True).comments]==['/* true */']
	doc=Document('A sentence here.\n// comment\nLast line.')
	before=doc.index.comments[0]
	doc.replace(3,3,'long ')
	assert doc.index.comments[0].start==before.start+5
	assert doc.text[doc.index.comments[0].start:doc.index.comments[0].end]=='// comment'


def test_comment_color_default_and_round_trip(tmp_path: Path) -> None:
	"""Verify comment color default and round trip.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'preferences.json')
	assert prefs.editor_colors['comment']=='#7f7f7f'
	prefs.save(editor_colors={'comment':'#556677'});prefs.save('icons')
	assert Preferences(prefs.path).editor_colors['comment']=='#556677'
