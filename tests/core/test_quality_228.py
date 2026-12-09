"""Verify import sharing and bounded diagnostics avoid retained source.

Import sharing and bounded diagnostics avoid repeated work and retained
source.
"""
from __future__ import annotations
import gc
import weakref
from tyx.core.document import Document
from tyx.services.rendering import Result, Renderer


def test_import_prefix_reused_without_rescanning_declarations() -> None:
	"""Verify import prefix reused without rescanning declarations."""
	doc=Document('#import "helper.typ": *\n'+'#figure(caption:[])[Body]\n'*100)
	first=doc.imports_before(doc.index.figures[0].span.start)
	class Once(list):
		def __iter__(self) -> None:
			"""Return an iterator over the values represented by this instance."""
			raise AssertionError('Repeated declaration scan')
	doc.index.declarations=Once(doc.index.declarations)
	for figure in doc.index.figures:
		assert doc.imports_before(figure.span.start) is first
	fragment=doc.fragment(doc.index.figures[0].body)
	assert fragment.imports_before(0) is first


def test_import_cache_invalidates_for_inplace_index_edits_and_releases_old_index() -> None:
	"""Verify import cache invalidates for inplace index edits."""
	doc=Document('Prose\n#import "one.typ": *\nMore\n#import "two.typ": *\nEnd')
	offset=doc.text.index('More')
	assert doc.imports_before(offset)=='#import "one.typ": *'
	doc.replace(0,0,'Many added words ')
	assert doc.imports_before(doc.text.index('More'))=='#import "one.typ": *'
	old=weakref.ref(doc.index)
	doc.replace(0,len(doc.text),'#import "new.typ": *\nEnd')
	assert doc.imports_before(len(doc.text))=='#import "new.typ": *'
	gc.collect();assert old() is None


def test_large_cached_preview_diagnostics_are_bounded() -> None:
	"""Verify large cached preview diagnostics are bounded."""
	renderer=Renderer()
	result=Result('error',error='Useful first line\n'+'x'*1_000_000)
	assert len(result.error)<8300 and result.error.startswith('Useful first line')
	assert result.error.endswith('(preview error truncated)')
	renderer.remember(result)
	assert renderer.cache['error'] is result
	renderer.close()
