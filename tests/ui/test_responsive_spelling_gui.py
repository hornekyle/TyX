"""Guard the idle timer and the identity of unchanged squiggle widgets."""
from __future__ import annotations
from typing import Any, Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from concurrent.futures import Future
import threading
import time

from tests.ui.test_gui import app, set_document, wait_for, pytestmark


def pump(app: Application, seconds: Any) -> None:
	"""Return the pump for the responsive spelling GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	seconds : object
		Test case seconds supplied to this regression check.
	"""
	end = time.monotonic()+seconds
	while time.monotonic() < end:
		app.update()
		time.sleep(.005)


def test_typing_restarts_timer_and_stale_results_are_discarded(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify typing restarts timer and stale results are discarded.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify()
	app.spell_language = 'en_US'
	overlay = app.editor.spelling
	monkeypatch.setattr(overlay, 'DELAY_MS', 150)
	requests = []
	def request(*args: Any) -> Any:
		"""Request the responsive spelling GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		future = Future()
		future.set_running_or_notify_cancel()
		requests.append((args, future))
		return future
	monkeypatch.setattr(app.spell_service, 'request_document', request)
	set_document(app, 'Hello mispellled')
	for _ in range(5):
		app.editor.insert('end-1c', ' ')
		pump(app, .025)
	assert requests == []
	wait_for(app, lambda: len(requests) == 1)
	app.editor.insert('end-1c', 'next')
	assert requests[0][0][-1].is_set()
	requests[0][1].set_result([(6, 16, 'mispellled', ['misspelled'])])
	pump(app, .03)
	assert not overlay.mistakes
	wait_for(app, lambda: len(requests) == 2)
	requests[1][1].set_result([])
	pump(app, .06)
	assert not overlay.mistakes


def test_squiggles_survive_typing_expose_and_rechecking(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify squiggles survive typing expose and rechecking.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify()
	app.spell_language = 'en_US'
	overlay = app.editor.spelling
	requests = []
	def request(language: str, source: str, prose_ranges: Any, *args: Any) -> Any:
		"""Request the responsive spelling GUI.

		Parameters
		----------
		language : str
			Language or dictionary identifier for the requested operation.
		source : str
			Source text or source resource consumed by the operation.
		prose_ranges : object
			Test case prose ranges supplied to this regression check.
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		requests.append(source)
		future = Future()
		start = source.index('mispellled')
		items=[(start,start+10,'mispellled',['misspelled'])] if any(span.start<=start and start+10<=span.end for span in prose_ranges) else []
		future.set_result(items)
		return future
	monkeypatch.setattr(app.spell_service, 'request_document', request)
	set_document(app, 'A mispellled word.\nMore prose.')
	wait_for(app, lambda: bool(overlay.canvases))
	original = tuple(overlay.canvases)
	for _ in range(8):
		app.editor.event_generate('<Expose>')
		app.update()
	assert tuple(overlay.canvases) == original
	app.editor.insert('1.0', 'Another ')
	pump(app, .06)
	assert tuple(overlay.canvases) == original
	assert overlay.mistakes[0][:2] == (10, 20)
	assert len(requests) == 1
	wait_for(app, lambda: len(requests) == 2)
	pump(app, .06)
	assert tuple(overlay.canvases) == original
	overlay.correct(overlay.mistakes[0], 'misspelled')
	assert app.document.text.startswith('Another A misspelled word.')


def test_only_the_changed_word_loses_its_underline(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify only the changed word loses its underline.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify()
	app.spell_language = 'en_US'
	overlay = app.editor.spelling
	def request(*args: Any) -> Any:
		"""Request the responsive spelling GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		future = Future()
		future.set_result([(0, 10, 'mispellled', []), (11, 21, 'mispellled', [])])
		return future
	monkeypatch.setattr(app.spell_service, 'request_document', request)
	set_document(app, 'mispellled mispellled')
	wait_for(app, lambda: len(overlay.canvases) == 2)
	retained = overlay.canvases[1]
	app.editor.insert('1.3', 'x')
	pump(app, .06)
	assert overlay.canvases == [retained]
	assert overlay.mistakes[0][0] == 12


def test_word_extraction_runs_in_worker(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify word extraction runs in worker.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import spelling
	if 'en_US' not in app.spell_service.languages:
		import pytest
		pytest.skip('No English dictionary')
	threads = []
	original = spelling.prose_words
	def extract(*args: Any) -> Iterator[Any]:
		"""Return the extract for the responsive spelling GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Yields
		------
		object
			The extract for the responsive spelling GUI.
		"""
		threads.append(threading.get_ident())
		yield from original(*args)
	monkeypatch.setattr(spelling, 'prose_words', extract)
	app.spell_language = 'en_US'
	set_document(app, 'Hello mispellled')
	wait_for(app, lambda: bool(app.editor.spelling.mistakes))
	assert threads and all(thread != threading.get_ident() for thread in threads)
