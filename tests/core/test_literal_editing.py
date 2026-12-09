"""Literal fast paths preserve complete parser results and boundary recovery."""
from __future__ import annotations
from typing import Any
import pytest
from tyx.core.document import Document
from tyx.core.syntax import Index


@pytest.mark.parametrize('source',[
	'#let text = "before after"\n= Heading <h>\nSee @h.',
	'#let text = "unfinished',
	'```python\nvalue = "text"\n```\n= Heading <h>\nSee @h.',
	'```python\nunfinished',
	'Before `raw text` after.',
])
def test_literal_typing_does_not_reparse_and_matches_complete_metadata(source: str,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify literal typing does not reparse and matches complete metadata.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tyx.core.code_editing as editing
	document=Document(source);_=document.index
	position=source.index('before')+3 if 'before' in source else source.index('value')+3 if 'value' in source else source.index('raw')+2 if 'raw' in source else len(source)
	def unexpected(*args: Any,**kwargs: Any) -> None:
		"""Return the unexpected for the literal editing.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Reparsed a stable literal')
	monkeypatch.setattr(editing,'Index',unexpected)
	for value in ('x','123',' @{not-a-reference} '):
		document.replace(position,position,value);position+=len(value)
		assert document.code_edit is not None
		expected=Index(document.text)
		for name in vars(expected):assert getattr(document.index,name)==getattr(expected,name),name


def test_content_block_quotes_keep_the_conservative_parser_path() -> None:
	"""Verify content block quotes keep the conservative parser path."""
	document=Document('Before #let x = [Quote " and unmatched (]\nAfter.');_=document.index
	start=document.text.index('unmatched');document.replace(start,start+2,']')
	expected=Index(document.text)
	for name in vars(expected):assert getattr(document.index,name)==getattr(expected,name),name
