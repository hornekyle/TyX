"""Conservative incremental indexing agrees with a fresh parse."""
from __future__ import annotations
import random
from dataclasses import is_dataclass
from tyx.core.document import Document
from tyx.core.syntax import Index
from tyx.core.spell_regions import eligibility_changes, intersect_prose, lines_covering, move_ranges


SOURCE = '''Plain words before $x$ after.
= Heading <h>
- List words
  continuation words
/ Term: body words
#figure(caption: [Caption])[Body] <f>
#let a=[Code]
End prose.
'''


def test_plain_edits_match_fresh_index_including_all_nested_offsets() -> None:
	"""Verify plain edits match fresh index including all nested offsets."""
	randomizer = random.Random(71)
	fast = 0
	for _ in range(700):
		document = Document(SOURCE)
		_ = document.index
		a = randomizer.randrange(len(SOURCE)+1)
		b = min(len(SOURCE), a+randomizer.randrange(3))
		value = randomizer.choice(['x', 'Hello', ' ', '.', '', '_', '\n', '"'])
		document.replace(a, b, value)
		if document.plain_edit:
			fast += 1
			expected = Index(document.text)
			for name in vars(expected):
				assert getattr(document.index, name) == getattr(expected, name), (a, b, value, name)
	assert fast > 150


def test_deletions_that_create_new_syntax_take_the_full_parser_path() -> None:
	"""Verify deletions that create new syntax take the full parser path."""
	for source, a, b in [('Text /a/ comment', 6, 7), ('Text # word', 6, 7), ('a1. item', 0, 1), ('Text _word_', 6, 7)]:
		document = Document(source)
		_ = document.index
		document.replace(a, b, '')
		assert not document.plain_edit
		assert document.index.commands == Index(document.text).commands


def test_dirty_regions_shift_and_include_changed_syntax_context() -> None:
	"""Verify dirty regions shift and include changed syntax context."""
	assert move_ranges([(10, 20)], 2, 2, 'abc') == [(13, 23)]
	assert lines_covering('one\ntwo\nthree', [(5, 6)]) == [(4, 8)]
	assert eligibility_changes([(0, 20)], [(0, 5)]) == [(5, 20)]
	prose = Index('one\ntwo\nthree').prose_ranges
	assert [(s.start, s.end) for s in intersect_prose(prose, [(4, 8)])] == [(4, 8)]


NEWLINE_SOURCES = [
	'Plain paragraph words.\nAnother line.\n',
	'\n\nWords\n\n',
	'- Item words\n  Continued words\n+ Next item\n',
	'/ Term: Definition words\n    Continued\n\nEnding prose',
	'Words 123. item\nWords = heading\nWords / Term: body',
	'Words *bold words* and _emphasis words_ after.\n',
	'Words // comment with *punctuation*\nFollowing line',
	'Words `raw text` and ```block\ncontent``` after',
	'#let a = [Words\nbody]\nFollowing words',
	'#strong[Some words and #emph[more words]]\n',
	'#figure(caption:[Caption words])[Body words] <fig>\nAfter',
	'Before $x + y$ <eq> after.\n= Heading <h>\nSee @h.',
]


def test_safe_newlines_match_full_parse_at_every_source_position() -> None:
	"""Verify safe newlines match full parse at every source position."""
	fast=0
	for source in NEWLINE_SOURCES:
		for position in range(len(source)+1):
			document=Document(source)
			_=document.index
			document.replace(position,position,'\n')
			if not document.plain_edit:continue
			fast+=1
			expected=Index(document.text)
			for name in vars(expected):
				assert getattr(document.index,name)==getattr(expected,name),(source,position,name)
	assert fast>100


def test_repeated_blank_lines_and_list_splits_stay_incremental() -> None:
	"""Verify repeated blank lines and list splits stay incremental."""
	for source,position in [('Paragraph words',len('Paragraph words')),('Words\n\nMore',6),('- Item body words',len('- Item body'))]:
		document=Document(source)
		_=document.index
		for _ in range(4):
			document.replace(position,position,'\n')
			assert document.plain_edit
			expected=Index(document.text)
			for name in vars(expected):
				assert getattr(document.index,name)==getattr(expected,name),(source,position,name)
			position+=1
