from __future__ import annotations
from typing import Any, Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.services.rendering import Result


def test_equation_can_apply_after_background_cache_evicts_preview(app: Application) -> None:
	"""Verify equation can apply after background cache evicts preview.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Before $x$ after')
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	draft.request_preview()
	wait_for(app,lambda:draft.key in app.rendered_results)
	app.renderer.clear()
	assert app.render_result(draft.key).png
	draft.apply();app.update();assert app.draft is None


def test_bad_equation_png_does_not_interrupt_polling(app: Application) -> None:
	"""Verify bad equation PNG does not interrupt polling.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'$x$');label=app.preview_bindings[0].widget
	app.show_equation_result(label,Result('bad',b'not a PNG'),app.active_tab)
	assert 'Equation error' in label.cget('text')
	app.show_equation_result(label,Result('missing'),app.active_tab)
	assert 'Equation error' in label.cget('text')
	app.after_cancel(app.poll_id);app.poll()
	assert app.poll_id is not None


def test_idle_poll_walks_render_sessions_once(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify idle poll walks render sessions once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app,'$x$ and $y$')
	wait_for(app,lambda:all(card.populated for card in app.preview_bindings))
	calls=[];original=app.render_sessions
	def sessions() -> Iterator[Any]:
		"""Return the sessions for the audit GUI.

		Yields
		------
		object
			The sessions for the audit GUI.
		"""
		calls.append(1);yield from original()
	monkeypatch.setattr(app,'render_sessions',sessions)
	app.after_cancel(app.poll_id);app.poll()
	assert len(calls)==1


def test_closed_spell_overlay_rejects_late_callbacks(app: Application) -> None:
	"""Verify closed spell overlay rejects late callbacks.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	overlay=app.editor.spelling;overlay.close()
	overlay.check();overlay.poll();overlay.paint();overlay.correct((0,1,'x',[]),'y')
	assert overlay.closed and overlay.future is None and not overlay.records
