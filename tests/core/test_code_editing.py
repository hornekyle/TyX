"""Expression boundaries and local code edits agree with complete indexing."""
from __future__ import annotations
import random
import pytest
from tyx.core.document import Document
from tyx.core.syntax import Index
from tyx.core.prose import prose_words


EXPRESSIONS=[
	'#if true [Yes] else [No]',
	'#if true [Yes] else if false { [Other] } else [No]',
	'#if (2 >\n 1) [Yes]',
	'#while false { break }',
	'#context text.lang',
	'#context counter(page).display()',
	'#context { let a = 1; a }',
	'#(1, 2).map(str).join(", ")',
	'#("a", "b").map(x => x + "x").join()',
	'#if true [#let v = "]"; Quote " and unmatched (] else [No]',
]


@pytest.mark.parametrize('expression',EXPRESSIONS)
def test_whole_expression_is_code_and_following_markup_is_not(expression: str) -> None:
	"""Verify whole expression is code and following markup is not.

	Parameters
	----------
	expression : str
		Test case expression supplied to this regression check.
	"""
	source='Before '+expression+' After.\nFollowing paragraph.'
	index=Index(source)
	assert any(source[s.start:s.end]==expression for s in index.commands)
	assert not any(s.start<=source.index('After.')<s.end for s in index.commands)
	words=[word for _,_,word in prose_words(source,index)]
	assert all(word not in ('true','false','lang','counter','break') for word in words)
	assert 'After' in words and 'Following' in words


@pytest.mark.parametrize('expression',EXPRESSIONS)
def test_expression_boundaries_inside_content(expression: str) -> None:
	"""Verify expression boundaries inside content.

	Parameters
	----------
	expression : str
		Test case expression supplied to this regression check.
	"""
	source='#strong['+expression+'] Tail'
	index=Index(source)
	assert any(source[s.start:s.end]==expression for s in index.commands)
	assert not any(s.start<=source.index('Tail')<s.end for s in index.commands)


CODE_SOURCES=[
	'Before #let value = (one: 12, two: "abc")\nEnd prose',
	'Before #{ let x = 12; x + 3 } After.\n- Item\n/ Term: Body',
	'Before #context text.lang After\n= Heading <h>\nSee @h.',
	'Before #if true [Output] else [Other] After.',
	'Before #while false { break } After.',
	'Before #(1, 2).map(str).join(", ") After.',
	'Before ```python\nvalue = "abc"\n``` After.',
	'Before `inline raw` After.',
	'Before /* nested /* comment */ end */ After.',
	'Before // line comment\nAfter.',
	'Before #let x = [Quote " and unmatched (]\nAfter.',
	'Before #for x in range(2) { [#x] } After.',
	'Before #text(size: 12pt)[Markup @ref] After.',
]


def test_local_code_edits_match_fresh_parse_for_all_fields() -> None:
	"""Verify local code edits match fresh parse for all fields."""
	rng=random.Random(25)
	fast=0
	for source in CODE_SOURCES:
		for _ in range(250):
			a=rng.randrange(len(source)+1);b=min(len(source),a+rng.randrange(3))
			value=rng.choice(['x',' ', '\n','"','[',']','{','}',':','/','*','`','', 'for','context'])
			document=Document(source);_=document.index
			document.replace(a,b,value)
			if not document.plain_edit:continue
			fast+=document.code_edit is not None
			expected=Index(document.text)
			for name in vars(expected):
				assert getattr(document.index,name)==getattr(expected,name),(source,a,b,value,name)
	assert fast>400


def test_editing_inline_command_name_does_not_leave_a_stale_code_boundary() -> None:
	"""Verify editing inline command name does not leave a stale code boundary."""
	document=Document('See #name followed by prose');_=document.index
	position=document.text.index(' followed')
	document.replace(position,position,'x')
	assert document.index.commands==Index(document.text).commands
	assert document.text[document.index.commands[0].start:document.index.commands[0].end]=='#namex'



def test_include_and_import_edits_keep_project_recollection() -> None:
	"""Verify include and import edits keep project recollection."""
	for source in ['#include "chapter.typ"','#import "module.typ": thing']:
		document=Document(source);_=document.index
		position=source.index('.typ')
		document.replace(position,position,'x')
		assert not document.plain_edit
		assert document.index.commands==Index(document.text).commands
