"""Word boundaries across Unicode prose, punctuation and code identifiers."""
from __future__ import annotations
import pytest
from tyx.core.word_navigation import word_offset


@pytest.mark.parametrize('source,position,direction,expected',[
	('alpha.beta_gamma + δέλτα',0,1,6),
	('alpha.beta_gamma + δέλτα',6,-1,0),
	('alpha.beta_gamma + δέλτα',8,1,19),
	('alpha.beta_gamma + δέλτα',19,-1,6),
	('e\u0301cho next',0,1,6),('e\u0301cho next',6,-1,0),
	('first\n\n  next',0,1,9),('first\n\n  next',9,-1,0),
	('',0,-1,0),('',0,1,0),('alpha',0,-1,0),('alpha',5,1,5),
])
def test_word_offsets(source: str, position: int, direction: int, expected: int) -> None:
	assert word_offset(source,position,direction)==expected
