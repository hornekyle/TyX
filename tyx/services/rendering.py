"""Bounded native rendering threads isolated from Tk in a preview process."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor


from collections.abc import Iterable
from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import json
from functools import cached_property


from tyx.settings.rendering import DEFAULT_RENDER_THREADS, validate_render_threads
from tyx.services.compilation import compile_pages
from tyx.services.preview_context import equation_context


@dataclass(frozen=True)
class Request:
	equation: str
	context: str = ""
	root: str = "."
	zoom: int = 100
	ppi: float = 96.0
	foreground: str = "#000000"
	background: str = "#ffffff"
	math_family: str = "New Computer Modern Math"
	math_size: int = 11
	math_weight: str = "normal"
	math_style: str = "normal"
	kind: str = "equation"
	width: float = 400.0
	setup_error: str = ''
	source_directory: str = ''
	project_root: str = ''

	@cached_property
	def key(self) -> str:
		"""Return the cache key for this complete rendering request.

		Returns
		-------
		str
			The cache key for this complete rendering request.
		"""
		return hashlib.sha256(repr(self).encode()).hexdigest()


@dataclass
class Result:
	key: str
	png: bytes | None = None
	error: str = ""

	def __post_init__(self) -> None:
		# Diagnostics can quote enormous source strings; cached errors need a bound.
		"""Record decoded image dimensions when a render result is constructed."""
		if len(self.error)>8192:self.error = self.error[:8192]+'\n… (preview error truncated)'


def render_equation(request: Request) -> Result:
	"""Render through typst-py's native bindings, never a command-line process.

	Parameters
	----------
	request : Request
		Immutable preview source, rendering options and filesystem context.

	Returns
	-------
	Result
		PNG bytes or a bounded diagnostic, keyed to the request.
	"""
	if request.kind == 'figure':return render_figure(request)
	try:
		source = (
			equation_context(request.context, request.equation) + "\n"
			f'#set page(width: auto, height: auto, margin: 3pt, fill: rgb("{request.background}"))\n'
			f'#set text(fill: rgb("{request.foreground}"))\n'
			f'#show math.equation: set text(font: {json.dumps(request.math_family)}, size: {request.math_size}pt, weight: {json.dumps("regular" if request.math_weight == "normal" else request.math_weight)}, style: {json.dumps(request.math_style)})\n'
			'#set math.equation(numbering: none)\n'
			+ request.equation
		)
		if request.project_root:pages = compile_pages(source, request.root, root_directory=request.project_root, ppi=request.ppi*request.zoom/100)
		else:pages = compile_pages(source, request.root, ppi=request.ppi*request.zoom/100)
		if len(pages) != 1:
			raise ValueError("Equation produced multiple pages; edit it in Source view.")
		return Result(request.key,pages[0])
	except Exception as error:
		return Result(request.key, error=str(error) or type(error).__name__)


def render_figure(request: Request) -> Result:
	"""Render a figure or command body with its imports and preview root.

	Render a figure/command markup body with prior imports and the preview
	root.

	Parameters
	----------
	request : Request
		Immutable preview source, rendering options and filesystem context.

	Returns
	-------
	Result
		Figure/command PNG bytes or a bounded diagnostic.
	"""
	try:
		if request.setup_error:raise ValueError(request.setup_error)
		source = (request.context + '\n'
			+ f'#set page(width: {max(10, request.width)}pt, height: auto, margin: 3pt, fill: rgb("{request.background}"))\n'
			+ f'#set text(fill: rgb("{request.foreground}"))\n'
			+ request.equation)
		pages = compile_pages(source, request.source_directory or request.root, root_directory=request.root,
			strict_root=True, ppi=request.ppi*request.zoom/100)
		if len(pages) != 1:raise ValueError('Preview body produced multiple pages.')
		return Result(request.key, pages[0])
	except Exception as error:
		return Result(request.key, error=str(error) or type(error).__name__)


_worker_threads: ThreadPoolExecutor | None = None


def start_render_threads(workers: int) -> None:
	"""Create native rendering threads inside the isolated preview process.

	Parameters
	----------
	workers : int
		Number of native rendering threads inside the preview process.
	"""
	from concurrent.futures import ThreadPoolExecutor
	global _worker_threads
	_worker_threads = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="tyx-preview")


def render_batch(requests: Iterable[Request]) -> list[Result]:
	"""Render a bounded batch, preserving input order and per-equation errors.

	Parameters
	----------
	requests : iterable of Request
		Preview requests, in the order in which they should be rendered.

	Returns
	-------
	list of Result
		One result per input request, preserving input order.
	"""
	if _worker_threads is None: raise RuntimeError('Rendering threads have not been started.')
	return list(_worker_threads.map(render_equation, requests))


class Renderer:
	"""Bound threaded preview work and cache bytes without exposing Tk to the GIL.

	Parameters
	----------
	workers : int, optional
		Number of rendering threads inside the background process. Default
		is four.
	"""

	MAX_CACHE_BYTES = 64 * 1024 * 1024

	def __init__(self, workers: int=DEFAULT_RENDER_THREADS) -> None:
		"""Initialize the renderer.

		Parameters
		----------
		workers : int, optional
			Workers used by this operation.
		"""
		self.workers = validate_render_threads(workers)
		self._restart_pending = False
		self.pool: ProcessPoolExecutor | None = None
		self.cache: OrderedDict[str, Result] = OrderedDict()
		self.pending: OrderedDict[str, Request] = OrderedDict()
		self.active: tuple[tuple[Request, ...], Future[list[Result]]] | None = None
		self.generation = self.active_generation = 0
		self.cache_bytes = 0
		self.closed = False

	def configure(self, workers: int) -> None:
		"""Change concurrency after the current batch, preserving images and work.

		Parameters
		----------
		workers : int
			Number of native rendering threads inside the preview process.
		"""
		workers = validate_render_threads(workers)
		if self.workers != workers:
			self.workers = workers
			self._restart_pending = self.pool is not None

	def make_pool(self) -> ProcessPoolExecutor:
		"""Keep native bindings that hold the GIL away from Tk's event loop.

		Returns
		-------
		concurrent.futures.ProcessPoolExecutor
			Single background process initialized with the rendering thread
			pool.
		"""
		from concurrent.futures import ProcessPoolExecutor
		import multiprocessing
		return ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"),
			initializer=start_render_threads, initargs=(self.workers,))

	def restart_pool(self) -> None:
		"""Release a broken process before attempting a fresh preview batch."""
		if self.pool is not None: self.pool.shutdown(wait=False, cancel_futures=True)
		self.pool = None
		self._restart_pending = False

	def remember(self, result: Result) -> None:
		"""Retain a rendering result in the bounded shared preview cache.

		Parameters
		----------
		result : Result
			Completed result to inspect, retain or display.
		"""
		previous = self.cache.pop(result.key, None)
		if previous is not None: self.cache_bytes -= len(previous.png or b'')
		self.cache[result.key] = result
		self.cache_bytes += len(result.png or b'')
		while len(self.cache)>1 and (len(self.cache)>128 or self.cache_bytes>self.MAX_CACHE_BYTES):
			_, old = self.cache.popitem(last=False)
			self.cache_bytes -= len(old.png or b'')

	def request(self, requests: Iterable[Request]) -> None:
		"""Replace queued work and deduplicate the active current-generation batch.

		Parameters
		----------
		requests : iterable of Request
			Preview requests, in the order in which they should be rendered.
		"""
		if self.closed: return
		self.pending = OrderedDict((r.key, r) for r in requests if r.key not in self.cache)
		if self.active and self.active_generation == self.generation:
			for request in self.active[0]: self.pending.pop(request.key, None)

	@property
	def has_work(self) -> bool:
		"""Report queued, active or pending worker reconfiguration work."""
		return bool(self.active or self.pending or self._restart_pending)

	def poll(self) -> None:
		"""Deliver completed batches and submit at most one bounded batch at a time."""
		if self.closed or not self.has_work:return
		from concurrent.futures.process import BrokenProcessPool
		if self.active and self.active[1].done():
			requests, future = self.active
			try:
				results = future.result()
			except BrokenProcessPool as error:
				results = [Result(r.key, error=str(error) or type(error).__name__) for r in requests]
				self.restart_pool()
			except Exception as error:
				results = [Result(r.key, error=str(error) or type(error).__name__) for r in requests]
			if self.active_generation == self.generation:
				for result in results: self.remember(result)
			self.active = None
		if self.active is None and self._restart_pending:
			if self.pool is not None: self.restart_pool()
			self._restart_pending = False
		if self.active is None and self.pending:
			requests = tuple(self.pending.popitem(last=False)[1] for _ in range(min(self.workers, len(self.pending))))
			try:
				if self.pool is None: self.pool = self.make_pool()
				try:
					future = self.pool.submit(render_batch, requests)
				except BrokenProcessPool:
					self.restart_pool()
					self.pool = self.make_pool()
					future = self.pool.submit(render_batch, requests)
			except Exception as error:
				for request in requests: self.remember(Result(request.key, error=str(error) or type(error).__name__))
			else:
				self.active = requests, future
				self.active_generation = self.generation

	def clear(self) -> None:
		"""Discard queued work and reject stale preview completions.

		Discard queued work and prevent old running batches from entering the
		cache.
		"""
		self.generation += 1
		self.cache.clear()
		self.cache_bytes = 0
		self.pending.clear()
		if self.active: self.active[1].cancel()

	def close(self) -> None:
		"""Cancel queued work and join the preview process before Tk is destroyed."""
		if self.closed: return
		self.closed = True
		self.pending.clear()
		if self.pool is not None: self.pool.shutdown(wait=True, cancel_futures=True)
		self.pool = None
		self.active = None
		self.cache.clear()
		self.cache_bytes = 0
