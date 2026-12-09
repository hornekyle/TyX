"""Source-safe emphasis indexing and incremental range shifts."""
from __future__ import annotations
from typing import Any


import pytest
from tyx.core.syntax import Index
from tyx.core.document import Document
from tyx.ui.editor.emphasis import styled_runs


@pytest.mark.parametrize('source,kinds',[
	('*bold* _italic_',['strong','emph']),('*_both_*',['emph','strong']),
	('_*both*_',['strong','emph']),
	('#strong[bold] #emph[italic]',['strong','emph']),
	('#strong([bold]) #emph(body: [italic])',['strong','emph']),
	('a*b*c a_b_c',[]),('\\*literal\\* \\_literal\\_',[]),
	('`*raw* _raw_` $a_b * c$ // *comment*',[]),
	('#let name = "*string*"\n#emph[yes]',['emph']),
	('*unclosed',[]),('*one\n\ntwo*',[]),
])
def test_markup_ranges(source: str,kinds: Any) -> None:
	"""Verify markup ranges.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	kinds : object
		Test case kinds supplied to this regression check.
	"""
	assert [span.kind for span in Index(source).formatting]==kinds


def test_incremental_ranges_and_nested_italic_toggle() -> None:
	"""Verify incremental ranges and nested italic toggle."""
	doc=Document('*some words* and _more words_');doc.index
	doc.replace(3,3,'new')
	assert doc.plain_edit and doc.index.formatting==Index(doc.text).formatting
	text='#emph[outer #emph[inner] outer]'
	assert not any(a<=text.index('inner')<b for a,b,_ in styled_runs(Index(text)))
