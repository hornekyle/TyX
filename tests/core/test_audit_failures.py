"""Verify containment of worker failures, cache pressure and stale work.

Injected worker failures, cache pressure and stale completions stay
contained.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from concurrent.futures import Future
from concurrent.futures.process import BrokenProcessPool
from types import SimpleNamespace
import pytest
from tyx.services.rendering import Renderer, Request, Result
from tyx.services.build import BuildRunner
from tyx.core.document import Document
from tyx.core.project import ProjectIndex
from tyx.core.search import decode_escapes


class Pool:
	def __init__(self,fail: bool=False) -> None:
		"""Initialize the pool.

		Parameters
		----------
		fail : bool, optional
			Whether to enable fail for this operation.
		"""
		self.jobs=[];self.fail=fail;self.closed=False
	def submit(self,fn: Any,request: Request) -> Any:
		"""Submit the pool.

		Parameters
		----------
		fn : object
			Callable that supplies the operation result.
		request : Request
			Request describing the work or resource to process.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if self.fail: raise BrokenProcessPool('Injected dead worker')
		future=Future();self.jobs.append((request,future));return future
	def shutdown(self,**kwargs: Any) -> None:
		"""Return the shutdown for the pool.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.closed=True


def renderer(monkeypatch: pytest.MonkeyPatch) -> Any:
	"""Return the renderer for the audit failures.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.

	Returns
	-------
	object
		The renderer for the audit failures.
	"""
	pools=[]
	def factory() -> Any:
		"""Return the factory for the renderer.

		Returns
		-------
		object
			The factory for the renderer.
		"""
		pool=Pool();pools.append(pool);return pool
	monkeypatch.setattr(Renderer,'make_pool',staticmethod(factory))
	renderer=Renderer(workers=1);renderer.pool=renderer.make_pool()
	return renderer,pools


def test_failed_worker_restarts_and_later_equations_complete(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify failed worker restarts and later equations complete.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	r,pools=renderer(monkeypatch)
	a,b=Request('$a$'),Request('$b$')
	r.request([a,b]);r.poll()
	pools[0].jobs[0][1].set_exception(BrokenProcessPool('Died'))
	r.poll()
	assert r.cache[a.key].error and pools[0].closed and len(pools)==2
	pools[1].jobs[0][1].set_result([Result(b.key,b'png')])
	r.poll();assert r.cache[b.key].png==b'png'
	r.close();r.close();r.poll()


def test_submit_failure_is_retried_without_escaping_poll(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify submit failure is retried without escaping poll.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	r,pools=renderer(monkeypatch);pools[0].fail=True
	request=Request('$x$');r.request([request]);r.poll()
	assert pools[0].closed and r.active[0][0].key==request.key
	r.close()


def test_refresh_discards_late_old_render_and_queues_same_key_again(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify refresh discards late old render and queues same key again.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	r,pools=renderer(monkeypatch);request=Request('$x$')
	r.request([request]);r.poll();old=pools[0].jobs[-1][1]
	old.set_running_or_notify_cancel()
	r.clear();r.request([request]);old.set_result([Result(request.key,b'stale')])
	r.poll();assert request.key not in r.cache
	pools[0].jobs[-1][1].set_result([Result(request.key,b'fresh')])
	r.poll();assert r.cache[request.key].png==b'fresh'
	r.close()


def test_render_cache_bounds_bytes_but_delivers_one_oversized_completion(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify render cache bounds bytes but delivers one oversized completion.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	r,_=renderer(monkeypatch);r.MAX_CACHE_BYTES=10
	for i in range(5):r.remember(Result(str(i),b'123456'))
	assert r.cache_bytes==6 and list(r.cache)==['4']
	r.remember(Result('large',b'x'*20))
	assert r.cache_bytes==20 and list(r.cache)==['large']
	r.clear();assert not r.cache and r.cache_bytes==0
	r.close()


def test_build_reader_failure_resets_state_and_preserves_error_output() -> None:
	"""Verify build reader failure resets state and preserves error output."""
	r=BuildRunner();r.future=Future();r.future.set_exception(RuntimeError('Reader failed'))
	r.process=SimpleNamespace(poll=lambda:0,returncode=0)
	assert r.poll()[0]==-1
	assert 'Reader failed' in r.drain() and r.future is None and r.process is None
	r.close();r.close()
	with pytest.raises(ValueError):r.start('echo ignored','.')


def test_project_cache_keeps_only_recent_documents(tmp_path: Path) -> None:
	"""Verify project cache keeps only recent documents.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	project=ProjectIndex()
	for i in range(260):
		path=tmp_path/f'{i}.typ';path.write_text(str(i));project.read(path,{},())
	assert len(project.cache)==256 and tmp_path/'0.typ' not in project.cache
	live=Document('unsaved',tmp_path/'0.typ')
	assert project.read(live.path,{live.path:live},()) is live


@pytest.mark.parametrize('value',[r'\uD800',r'\U0000DFFF',r'\U00110000'])
def test_invalid_unicode_escapes_cannot_reach_tk(value: Any) -> None:
	"""Verify invalid unicode escapes cannot reach Tk.

	Parameters
	----------
	value : object
		Value to validate, assign or convert.
	"""
	with pytest.raises(ValueError):decode_escapes(value)


def test_worker_recreation_failure_becomes_equation_error(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify worker recreation failure becomes equation error.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	r,pools=renderer(monkeypatch);pools[0].fail=True
	monkeypatch.setattr(Renderer,'make_pool',staticmethod(lambda:(_ for _ in ()).throw(OSError('No process slots'))))
	request=Request('$x$');r.request([request]);r.poll()
	assert 'No process slots' in r.cache[request.key].error
	r.close()


def test_build_streaming_mode_does_not_keep_a_second_complete_log(tmp_path: Path) -> None:
	"""Verify build streaming mode does not keep a second complete log.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	import sys, shlex, time
	r=BuildRunner(retain_output=False)
	try:
		r.start(shlex.quote(sys.executable)+' -c '+shlex.quote('print("streamed")'),tmp_path)
		deadline=time.monotonic()+5;result=None
		while result is None and time.monotonic()<deadline:
			result=r.poll();time.sleep(.01)
		assert result==(0,'') and r.drain()=='streamed\n'
	finally:r.close()
