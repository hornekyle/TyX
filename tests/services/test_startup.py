"""Startup I/O overlaps without Tk, and optional workers remain lazy."""
from __future__ import annotations
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
	import pytest


from threading import Barrier,get_ident
from types import SimpleNamespace
import subprocess
import sys

from tyx.application import startup
from tyx.services.rendering import Renderer


def test_independent_discovery_runs_concurrently_off_main_thread(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify independent discovery runs concurrently off main thread.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	barrier=Barrier(3);threads=[];closed=[]
	service=SimpleNamespace(close=lambda:closed.append(True))
	def spelling() -> Any:
		"""Return the spelling for the startup.

		Returns
		-------
		object
			The spelling for the startup.
		"""
		threads.append(get_ident());barrier.wait(timeout=5);return service
	def palette() -> Any:
		"""Return the palette for the startup.

		Returns
		-------
		object
			The palette for the startup.
		"""
		threads.append(get_ident());barrier.wait(timeout=5);return {'colors':{}}
	monkeypatch.setattr(startup,'load_spelling',spelling)
	monkeypatch.setattr(startup,'load_palette',palette)
	with startup.StartupResources() as resources:
		spelling_future=resources.spelling;palette_future=resources.palette
		barrier.wait(timeout=5)
		assert resources.spell_service() is service
		assert resources.palette.result()=={'colors':{}}
	assert len(set(threads))==2 and get_ident() not in threads and not closed


def test_failed_startup_releases_unclaimed_spelling_service(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify failed startup releases unclaimed spelling service.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from threading import Event
	closed=Event()
	monkeypatch.setattr(startup,'load_spelling',lambda:SimpleNamespace(close=closed.set))
	monkeypatch.setattr(startup,'load_palette',lambda:{})
	with startup.StartupResources() as resources:resources.spelling.result()
	assert closed.wait(2)


def test_blank_document_does_not_construct_render_pool(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify blank document does not construct render pool.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	def unexpected() -> None:
		"""Return the unexpected for the startup."""
		raise AssertionError('Unused rendering pool created')
	monkeypatch.setattr(Renderer,'make_pool',staticmethod(unexpected))
	renderer=Renderer();renderer.poll();renderer.close()
	assert renderer.pool is None


def test_cli_help_does_not_import_gui_or_rendering() -> None:
	"""Verify CLI help does not import GUI or rendering."""
	code="""import sys
from tyx.cli import main
sys.argv=['tyx','--help']
try:main()
except SystemExit as error:assert error.code==0
assert 'tyx.app' not in sys.modules
assert 'tkinter' not in sys.modules
assert 'PIL' not in sys.modules
assert 'multiprocessing' not in sys.modules
"""
	subprocess.run([sys.executable,'-c',code],check=True,capture_output=True,text=True,timeout=10)


def test_first_equation_constructs_worker_and_close_releases_it(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify first equation constructs worker and close releases it.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from concurrent.futures import Future
	from tyx.services.rendering import Request, Result
	created=[];closed=[]
	class Pool:
		def submit(self,function: Callable[..., Any],request: Request) -> Any:
			"""Submit the pool.

			Parameters
			----------
			function : Callable[..., object]
				Callable that supplies the operation result.
			request : Request
				Request describing the work or resource to process.

			Returns
			-------
			object
				Fixture or simulated result consumed by the test.
			"""
			future=Future();future.set_result([Result(r.key,b'png') for r in request]);return future
		def shutdown(self,**kwargs: Any) -> None:
			"""Return the shutdown for the pool.

			Parameters
			----------
			**kwargs : dict, optional
				Additional keyword options supplied to the underlying operation.
			"""
			closed.append(True)
	def factory() -> Any:
		"""Return the factory for the startup.

		Returns
		-------
		object
			The factory for the startup.
		"""
		created.append(True);return Pool()
	monkeypatch.setattr(Renderer,'make_pool',staticmethod(factory))
	renderer=Renderer();assert not created
	request=Request('$x$');renderer.request([request]);renderer.poll();renderer.poll()
	assert created==[True] and renderer.cache[request.key].png==b'png'
	renderer.close();assert closed==[True]


def test_optional_modules_are_not_loaded_with_the_application() -> None:
	"""Verify optional modules are not loaded with the application."""
	code="""import sys
import tyx.app
assert 'tyx.file_dialogs' not in sys.modules
assert 'asyncio' not in sys.modules
assert 'multiprocessing' not in sys.modules
"""
	subprocess.run([sys.executable,'-c',code],check=True,capture_output=True,text=True,timeout=10)
