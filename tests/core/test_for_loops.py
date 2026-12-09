"""Verify complete loop ranges stop before following prose.

For-loop command ranges include headers/bodies and stop before following
prose.
"""
from __future__ import annotations
from typing import Any


import pytest
from tyx.core.syntax import Index


@pytest.mark.parametrize('loop',[
	'#for x in (1, 2, 3) { [#x] }',
	'#for (key, value) in (a: 1, b: 2) [#key: #value]',
	'#for x in range(3)\n[\n  Item #x\n]',
	'#for x in\n  range(3)\n{\n  [Item #x]\n}',
	'#for x in [abc] [#x]',
	'#for x in { (1, 2) } [#x]',
	'#for x in range(3).map(x => { x + 1 }) { [#x] }',
	'#for x /* in [ ignored */ in ("}", "]", "in") [#x]',
	'#for x in range(2) [Quote " and unmatched prose ( are fine.]',
	'#for x in range(2) [#for y in (" ] ",) { [#x #y] }]',
	'#for x in range(2) { for y in range(2) { [#x #y] } }',
	'#for x in range(2) { // } ]\n  [#x]\n}',
])
def test_entire_loop_is_command_without_following_prose(loop: Any) -> None:
	"""Verify entire loop is command without following prose.

	Parameters
	----------
	loop : object
		Test case loop supplied to this regression check.
	"""
	source='Before. '+loop+' After.\nNormal paragraph.'
	index=Index(source)
	assert any(source[span.start:span.end]==loop for span in index.commands)
	assert not any(span.start<=source.index('After.')<span.end for span in index.commands)
	assert all(not any(span.start<=i<span.end for span in index.prose_ranges)
		for i in range(source.index(loop),source.index(loop)+len(loop)))


@pytest.mark.parametrize('source',[
	'#for x in range(2) [Item #x]',
	'for x in range(2) { [Item #x] }',
])
def test_loops_in_code_argument_fields(source: str) -> None:
	"""Verify loops in code argument fields.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	"""
	assert any(span.start==0 and span.end==len(source) for span in Index(source,code=True).commands)


def test_loops_inside_captions_and_commands() -> None:
	"""Verify loops inside captions and commands."""
	loop='#for x in range(2) { [#x] }'
	source=f'#figure(caption:[{loop}])[Body]\n#note[{loop}]'
	index=Index(source,inline_commands=['note'])
	assert sum(source[s.start:s.end]==loop for s in index.commands)==2
	assert len(index.figures)==len(index.custom_commands)==1


def test_loops_keep_raw_labels_references_and_equations_indexed() -> None:
	"""Verify loops keep raw labels references and equations indexed."""
	source='#for x in range(2) [ `#raw` $x$ <eq> See @eq. ] Tail'
	index=Index(source)
	assert [source[s.start:s.end] for s in index.raw]==['`#raw`']
	assert [s.name for s in index.labels]==['eq']
	assert [s.name for s in index.references]==['eq']
	assert len(index.all_equations)==1


@pytest.mark.parametrize('source',[
	'Ordinary for x in values [markup].',
	'`#for x in (1, 2) { text }`',
	'// #for x in (1, 2) { text }',
	'\\#for x in (1, 2) { text }',
])
def test_non_code_loops_do_not_become_commands(source: str) -> None:
	"""Verify non code loops do not become commands.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	"""
	assert not Index(source).commands


def test_incomplete_header_does_not_consume_next_paragraph() -> None:
	"""Verify incomplete header does not consume next paragraph."""
	source='#for x in range(2)\nFollowing text [ordinary content].'
	assert not any(s.start==0 and s.end>4 for s in Index(source).commands)


def test_incomplete_body_is_styled_while_typing() -> None:
	"""Verify incomplete body is styled while typing."""
	source='#for x in range(2) {\n  [#x]'
	assert any(s.start==0 and s.end==len(source) for s in Index(source).commands)
