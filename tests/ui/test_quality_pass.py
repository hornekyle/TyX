"""Work-count and lifetime regressions for the second optimization pass."""
from __future__ import annotations
from tyx.ui.preview.binding import PreviewBinding
from tyx.ui.preview.controller import PreviewController
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import pytest


import random
import re
from types import SimpleNamespace
from concurrent.futures import Future
from tyx.ui.editor.gutter import edited_line_starts
from tyx.core.syntax import duplicate_names, Index
from tyx.ui.app import Application
from tyx.services.rendering import Renderer, Result


def test_incremental_line_index_matches_complete_scan() -> None:
	"""Verify incremental line index matches complete scan."""
	rng=random.Random(193)
	text='α\n\nword\nlast';starts=[0]+[m.end() for m in re.finditer('\n',text)]
	for _ in range(400):
		a=rng.randrange(len(text)+1);b=rng.randrange(a,len(text)+1)
		value=''.join(rng.choices('abα\n',k=rng.randrange(8)))
		starts=edited_line_starts(starts,a,b,value);text=text[:a]+value+text[b:]
		assert starts==[0]+[m.end() for m in re.finditer('\n',text)]


def test_duplicates_do_not_repeatedly_count_names() -> None:
	"""Verify duplicates do not repeatedly count names."""
	class Names(list):
		def count(self,*args: Any) -> None:
			"""Return the count for the names.

			Parameters
			----------
			*args : tuple, optional
				Additional positional values supplied by the caller.
			"""
			raise AssertionError('Quadratic duplicate check')
	names=Names([f'label-{i}' for i in range(5000)]+['label-8','label-0'])
	assert duplicate_names(names)==['label-0','label-8']
	assert Index('= A <same>\n= B <same>\n@missing').problems==(['same'],['missing'])


def test_pin_only_used_results_without_cache_copy_or_pin_dictionary_rebuild() -> None:
	"""Verify pin only used results without cache copy or pin dictionary rebuild."""
	class Cache(dict):
		def keys(self) -> None:
			"""Return the keys for the cache."""
			raise AssertionError('Cache iteration')
		def items(self) -> None:
			"""Return the items for the cache."""
			raise AssertionError('Cache iteration')
		def __iter__(self) -> None:
			"""Return an iterator over the values represented by this instance."""
			raise AssertionError('Cache iteration')
	live=Result('live',b'png');evicted=Result('evicted',b'pinned');unrelated=Result('other',b'not needed')
	pins={'evicted':evicted,'closed':Result('closed',b'dropped')}
	fake=SimpleNamespace(rendered_results=pins,renderer=SimpleNamespace(cache=Cache(live=live,other=unrelated)))
	session=SimpleNamespace(preview_bindings=[PreviewBinding(None,'live'),PreviewBinding(None,'evicted',True)],draft=None)
	controller=PreviewController(fake,fake.renderer)
	controller.results=pins
	controller.retain_render_results([session])
	assert controller.results is pins and pins=={'live':live,'evicted':evicted}
	controller.retain_render_results([]);assert pins=={}


def test_renderer_close_releases_completed_future_and_cache(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify renderer close releases completed future and cache.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	class Pool:
		def shutdown(self,**kwargs: Any) -> None:
			"""Return the shutdown for the pool.

			Parameters
			----------
			**kwargs : dict, optional
				Additional keyword options supplied to the underlying operation.
			"""
			pass
	monkeypatch.setattr(Renderer,'make_pool',staticmethod(Pool))
	r=Renderer();result=Result('x',b'x'*1024);future=Future();future.set_result(result)
	r.remember(result);r.active=((),future)
	r.close();r.close()
	assert r.pool is None and r.active is None and not r.cache and r.cache_bytes==0
