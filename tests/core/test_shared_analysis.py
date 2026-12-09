"""Snapshot analysis is shared without coupling fragment edits or history."""
from __future__ import annotations
import pytest
from collections.abc import Iterator
from tyx.core.syntax import Index
from tyx.core.document import Document
from tyx.core.source_types import Span
from tyx.core.formatting import styled_runs
from tyx.core.analysis_cache import AnalysisCache


def test_fragments_share_layout_index_and_runs_but_keep_edits_separate(monkeypatch: pytest.MonkeyPatch) -> None:
	import tyx.core.formatting as formatting
	parent=Document('\n\t*Strong* _italic_ $x$\n')
	span=Span(0,len(parent.text),'body')
	one=parent.fragment(span,True);two=parent.fragment(span,True)
	assert one.layout is two.layout and one.index is two.index
	calls=[];original=formatting.compose_runs
	def compose(index: Index) -> Iterator[tuple[int,int,str]]:
		calls.append(True);return original(index)
	monkeypatch.setattr(formatting,'compose_runs',compose)
	assert tuple(styled_runs(one.index))==tuple(styled_runs(two.index))
	assert len(calls)==1
	one.replace(0,0,'Added ')
	assert one.index is not two.index and two.text=='*Strong* _italic_ $x$'
	assert parent.text=='\n\t*Strong* _italic_ $x$\n'
	assert two.serialized_text==parent.text
	assert tuple(styled_runs(one.index))!=tuple(styled_runs(two.index))


def test_nested_fragments_share_syntax_and_root_edits_invalidate() -> None:
	parent=Document('*bold* and _italic_')
	span=Span(0,len(parent.text),'body')
	one=parent.fragment(span);two=parent.fragment(span)
	child=Span(0,6,'body')
	assert one.fragment(child).index is two.fragment(child).index
	assert one.index is two.index
	previous=one.index
	parent.replace(0,0,'New ')
	current=parent.fragment(Span(0,len(parent.text),'body'))
	assert current.index is not previous
	assert one.index is two.index  # Existing snapshots retain independent draft content.


def test_incremental_edits_never_reuse_old_emphasis_ranges() -> None:
	doc=Document('Before *bold* after')
	old=tuple(styled_runs(doc.index))
	doc.replace(0,0,'More ')
	new=tuple(styled_runs(doc.index))
	assert new==tuple((a+5,b+5,tag) for a,b,tag in old)
	doc.undo(0)
	assert tuple(styled_runs(doc.index))==old


def test_contexts_share_by_declaration_boundary_and_change_with_source(monkeypatch: pytest.MonkeyPatch) -> None:
	doc=Document('#let x = 1\nText $x$ and $x$')
	index=doc.index;calls=[];original=index.context_before
	def context(offset: int) -> str:
		calls.append(offset);return original(offset)
	monkeypatch.setattr(index,'context_before',context)
	assert doc.context_before(len(doc.text))==doc.context_before(len(doc.text)-1)
	assert len(calls)==1
	monkeypatch.undo()
	doc.replace(doc.text.index('1'),doc.text.index('1')+1,'2')
	assert '2' in doc.context_before(len(doc.text))


def test_analysis_cache_bounds_and_explicit_command_keys() -> None:
	cache=AnalysisCache();cache.MAX_ENTRIES=2;cache.MAX_INPUT_BYTES=12
	for value in range(4):cache.get(value,lambda:value,cost=5)
	assert len(cache.entries)==2 and cache.input_bytes==10
	cache.get('oversized',lambda:'large',cost=20)
	assert 'oversized' not in cache.entries
	doc=Document('')
	first=doc.shared_index('#foo()[body]',commands=())
	second=doc.shared_index('#foo()[body]',commands=('foo',))
	assert first is not second
