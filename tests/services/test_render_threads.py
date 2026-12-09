"""Thread overlap, cache generations, native fonts and subprocess isolation."""
from __future__ import annotations
from typing import Any, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from concurrent.futures import Future
from threading import Barrier, get_ident
import time
import pytest
from tyx.services import rendering as render
from tyx.services.rendering import Renderer, Request, Result


@pytest.mark.parametrize('workers',[2,4,6])
def test_batch_uses_distinct_threads_and_preserves_order(monkeypatch: pytest.MonkeyPatch,workers: int) -> None:
	barrier=Barrier(workers);threads=set()
	def fake(request: Request) -> Any:
		threads.add(get_ident());barrier.wait(timeout=5)
		return Result(request.key,b'png')
	monkeypatch.setattr(render,'render_equation',fake)
	render.start_render_threads(workers)
	requests=[Request(f'$x_{i}$') for i in range(workers)]
	try:results=render.render_batch(requests)
	finally:render._worker_threads.shutdown(wait=True)
	assert len(threads)==workers
	assert [r.key for r in results]==[r.key for r in requests]


def test_bounded_batches_deduplicate_and_replace_waiting_work(monkeypatch: pytest.MonkeyPatch) -> None:
	class Pool:
		def __init__(self) -> None:self.jobs=[]
		def submit(self,fn: Any,requests: Iterable[Request]) -> Any:
			future=Future();self.jobs.append((requests,future));return future
		def shutdown(self,**kwargs: Any) -> None:pass
	pool=Pool();monkeypatch.setattr(Renderer,'make_pool',lambda self:pool)
	r=Renderer(workers=2);a,b,c,d=[Request(f'$x_{i}$') for i in range(4)]
	try:
		r.request([a,a,b,c]);r.poll()
		assert pool.jobs[0][0]==(a,b) and list(r.pending)==[c.key]
		r.request([a,b,d]);assert list(r.pending)==[d.key]
		pool.jobs[0][1].set_result([Result(b.key,b'b'),Result(a.key,b'a')]);r.poll()
		assert r.cache[a.key].png==b'a' and pool.jobs[1][0]==(d,)
	finally:r.close()


def test_real_threaded_worker_keeps_parent_responsive(tmp_path: Path) -> None:
	r=Renderer(workers=6)
	requests=[Request(f'$ integral_0^1 x^{i+2} dif x $',root=str(tmp_path)) for i in range(12)]
	try:
		r.request(requests);ticks=0;deadline=time.monotonic()+20
		while len(r.cache)<len(requests) and time.monotonic()<deadline:
			r.poll();ticks+=1;time.sleep(.005)
		assert len(r.cache)==len(requests) and ticks>1
		assert all(value.png and not value.error for value in r.cache.values())
	finally:r.close()


def test_font_collection_is_reused_and_changed_imports_are_fresh(tmp_path: Path) -> None:
	from tyx.services.compilation import preview_fonts
	assert preview_fonts() is preview_fonts()
	path=tmp_path/'value.typ';request=Request('$ #value $','#import "value.typ": value',str(tmp_path))
	path.write_text('#let value = 1');first=render.render_equation(request)
	path.write_text('#let value = 999999');second=render.render_equation(request)
	assert first.png and second.png and first.png!=second.png


@pytest.mark.parametrize('workers',[0,-1,True,2.5])
def test_invalid_thread_count(workers: int) -> None:
	with pytest.raises(ValueError):Renderer(workers=workers)


def test_clear_discards_all_old_batch_results(monkeypatch: pytest.MonkeyPatch) -> None:
	class Pool:
		def __init__(self) -> None:self.jobs=[]
		def submit(self,fn: Any,requests: Iterable[Request]) -> Any:
			future=Future();future.set_running_or_notify_cancel()
			self.jobs.append((requests,future));return future
		def shutdown(self,**kwargs: Any) -> None:pass
	pool=Pool();monkeypatch.setattr(Renderer,'make_pool',lambda self:pool)
	r=Renderer(workers=2);requests=[Request('$x$'),Request('$y$')]
	try:
		r.request(requests);r.poll();old=pool.jobs[0][1]
		r.clear();r.request(requests)
		old.set_result([Result(q.key,b'stale') for q in requests]);r.poll()
		assert not r.cache and len(pool.jobs)==2
		pool.jobs[1][1].set_result([Result(q.key,b'fresh') for q in requests]);r.poll()
		assert all(r.cache[q.key].png==b'fresh' for q in requests)
	finally:r.close()
