"""Search and replacement planning never mutate the canonical source."""
from __future__ import annotations
import pytest
from tyx.core.search import decode_escapes, find_matches, replacement_edits
from tyx.core.document import Document


def test_escapes_preserve_unicode_and_support_c_codes() -> None:
	"""Verify escapes preserve unicode and support c codes."""
	assert decode_escapes(r'α\n\t\r\\\x41\101\u03b2')=='α\n\t\r\\AAβ'
	assert decode_escapes(r'\alpha')=='\a'+'lpha'
	assert decode_escapes(r'\q')==r'\q'


def test_literal_and_regex_search_replacements_and_selection() -> None:
	"""Verify literal and regex search replacements and selection."""
	source='Cat cat scatter\ncat CAT'
	assert len(find_matches(source,'cat'))==5
	assert len(find_matches(source,'cat',whole_word=True))==4
	assert len(find_matches(source,'cat',case_sensitive=True))==3
	matches=find_matches(source,'cat',scope=(4,7))
	assert [(item.start,item.end,item.line,item.column) for item in matches]==[(4,7,1,5)]
	matches=find_matches('a1 a2',r'a(\d)',regex=True)
	matches[0].checked=False
	assert replacement_edits(matches,r'b\1',regex=True)==[(3,5,'b2')]
	assert replacement_edits(find_matches('x','x'),r'\n',escapes=True)==[(0,1,'\n')]
	assert len(find_matches('α\nβ',r'α\nβ',escapes=True))==1
	assert not find_matches('α\nβ',r'α\nβ')


def test_zero_width_invalid_patterns_and_atomic_replace_all() -> None:
	"""Verify zero width invalid patterns and atomic replace all."""
	assert len(find_matches('aa',r'(?=a)',regex=True))==2
	for query,options in [('',{}),('[',{'regex':True})]:
		with pytest.raises(ValueError):find_matches('source',query,**options)
	with pytest.raises(ValueError):decode_escapes(r'\xGG')
	doc=Document('one one one')
	matches=find_matches(doc.text,'one');matches[1].checked=False
	doc.replace_many(replacement_edits(matches,'two'))
	assert doc.text=='two one two'
	doc.undo(0);assert doc.text=='one one one'
