"""Word-sized invalidation includes splits, joins and changed URL eligibility."""
from __future__ import annotations
from typing import Any


from types import SimpleNamespace
import pytest
from tyx.core.spell_regions import edited_words, intersect_prose
from tyx.core.prose import prose_words
from tyx.core.syntax import Index


@pytest.mark.parametrize('before,start,end,value,expected',[
	('old words remain',4,4,'new ',['new']),
	('old words remain',5,5,'X',['wXords']),
	('old words remain',7,8,'',['wors']),
	('old words remain',4,9,'fresh',['fresh']),
	('old words remain',4,9,'',[]),
	('old words remain',3,3,' ',[]),
	('old words remain',3,3,'\n',[]),
	('old words remain',6,6,' ',['wo','rds']),
	('old words remain',3,4,'',['oldwords']),
	('one,two three',1,2,'X',['oXe']),
	('one two three',3,3,'.',[]),
	('typo keep',0,5,'',[]),
	('keep typo',5,9,'',[]),
	('λ🙂 word remain',4,4,'α',['wαord']),
	('other example.com end',6,6,'https://',[]),
	('other https://example.com end',6,14,'',['example','com']),
	('other www.example.com end',10,11,'X',[]),
	('other personexample.com end',12,12,'@',[]),
])
def test_only_changed_words_are_selected(before: Any,start: int,end: int,value: Any,expected: Any) -> None:
	"""Verify only changed words are selected.

	Parameters
	----------
	before : object
		State or source content captured before the change.
	start : int
		Inclusive start of the affected range.
	end : int
		Exclusive end of the affected range.
	value : object
		Value to validate, assign or convert.
	expected : object
		Test case expected supplied to this regression check.
	"""
	after=before[:start]+value+before[end:]
	ranges=edited_words(before,after,start,end,value)
	selected=intersect_prose(Index(after).prose_ranges,ranges)
	assert [word for a,b,word in prose_words(after,SimpleNamespace(prose_ranges=selected))]==expected
