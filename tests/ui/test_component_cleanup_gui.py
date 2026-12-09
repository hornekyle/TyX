"""Dispose spelling state before Tk deletes embedded recursive editors."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from concurrent.futures import Future
import pytest
from tests.ui.test_gui import app, set_document, wait_for, pytestmark
from tyx.ui.editor.spell_overlay import SpellOverlay


def fake_spelling(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Create a spelling test fixture.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.spell_language='en_US'
	monkeypatch.setattr(SpellOverlay,'DELAY_MS',1)
	def request(language: str,source: str,*args: Any) -> Any:
		"""Request the fake spelling.

		Parameters
		----------
		language : str
			Language or dictionary identifier for the requested operation.
		source : str
			Source text or source resource consumed by the operation.
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		future=Future()
		a=source.find('mispellled')
		future.set_result([] if a<0 else [(a,a+10,'mispellled',['misspelled'])])
		return future
	monkeypatch.setattr(app.spell_service,'request_document',request)


@pytest.mark.parametrize('field',['caption','body'])
def test_spelling_correction_then_figure_apply(app: Application,monkeypatch: pytest.MonkeyPatch,field: Any) -> None:
	"""Verify spelling correction then figure apply.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	field : object
		Test case field supplied to this regression check.
	"""
	fake_spelling(app,monkeypatch)
	errors=[]
	app.report_callback_exception=lambda *args:errors.append(args)
	source='#figure(caption:[mispellled caption])[mispellled body] <fig>'
	set_document(app,source)
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	session=getattr(draft,field)
	overlay=session.editor.spelling
	wait_for(app,lambda:bool(overlay.mistakes))
	overlay.correct(overlay.mistakes[0],'misspelled')
	# The sibling field still has spelling marks when the figure is folded.
	other=draft.body if field=='caption' else draft.caption
	wait_for(app,lambda:bool(other.editor.spelling.records))
	draft.apply()
	app.update()
	assert app.draft is None
	assert f'misspelled {field}' in app.document.text
	for child in draft.sessions:
		assert child.editor.spelling.closed
		assert not child.editor.spelling.records
		assert not app.tk.call('info','commands',child.editor._raw)
		assert not app.tk.call('info','commands',child.editor._w)
	assert not errors,errors
	# Undo and reopening must remain functional after disposal.
	app.undo();app.update()
	assert app.document.text==source
	app.open_component(app.document.index.figures[0].span)
	app.draft.cancel();app.update()


def test_dispose_editor_after_native_parent_already_destroyed(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify dispose editor after native parent already destroyed.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	fake_spelling(app,monkeypatch)
	set_document(app,'#figure(caption:[mispellled])[body]')
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	editor=draft.caption.editor
	wait_for(app,lambda:bool(editor.spelling.records))
	# Tk may delete a window itself, outside Python's Widget.destroy().
	app.tk.call('destroy',editor._w)
	editor.destroy()
	editor.destroy()
	assert editor.spelling.closed and not editor.spelling.records
	assert not app.tk.call('info','commands',editor._w)


@pytest.mark.parametrize('action',['cancel','close_tab'])
def test_discard_figure_with_spelling_marks_and_pending_work(app: Application,monkeypatch: pytest.MonkeyPatch,action: str) -> None:
	"""Verify discard figure with spelling marks and pending work.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	action : str
		Action identifier or callback to dispatch.
	"""
	fake_spelling(app,monkeypatch)
	errors=[]
	app.report_callback_exception=lambda *args:errors.append(args)
	set_document(app,'#figure(caption:[mispellled])[mispellled]')
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	wait_for(app,lambda:all(session.editor.spelling.records for session in draft.sessions))
	for session in draft.sessions:
		session.editor.spelling.schedule(force=True)
		session.editor.viewport_paint.request()
	if action=='cancel': draft.cancel()
	else:
		monkeypatch.setattr('tyx.ui.editor.editing.messagebox.askyesnocancel',lambda *a,**k:False)
		app.close_tab()
	app.update()
	for session in draft.sessions:
		overlay=session.editor.spelling
		assert overlay.closed and not overlay.records and not overlay.drawings
		assert all(getattr(overlay,name) is None for name in ('timer','paint_timer','poll_timer','add_timer'))
	assert not errors,errors
