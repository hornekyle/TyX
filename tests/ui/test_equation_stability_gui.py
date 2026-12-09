"""Verify typing retains unchanged equation widgets and images.

Displayed equations own their images; typing never replaces unchanged
previews.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


import gc
import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark


def ready(app: Application) -> None:
	"""Return the ready for the equation stability GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	wait_for(app,lambda:all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	app.update()


def test_displayed_equations_survive_cache_cleanup_and_real_keypresses(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify displayed equations survive cache cleanup and real keypresses.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'Type here\n\n$ x^2 $\n\n$x$\n#figure(caption:[Caption $y$])[Body $z$]\n')
	ready(app)
	cards=[card for session in app.render_sessions() for card in session.preview_bindings]
	names=[app.tk.splitlist(card.widget.cget('image'))[0] for card in cards]
	assignments=[]
	for label,_,_ in cards:
		original=label.configure
		def configure(*args: Any,_original: Any=original,**kwargs: Any) -> Any:
			"""Configure the equation stability GUI.

			Parameters
			----------
			_original : object, optional
				Test case original supplied to this regression check.
			*args : tuple, optional
				Additional positional values supplied by the caller.
			**kwargs : dict, optional
				Additional keyword options supplied to the underlying operation.

			Returns
			-------
			object
				Fixture or simulated result consumed by the test.
			"""
			if 'image' in kwargs:assignments.append(kwargs['image'])
			return _original(*args,**kwargs)
		monkeypatch.setattr(label,'configure',configure)
	app.photos.clear();gc.collect()
	app.editor.focus_force();app.editor.mark_set('insert','1.end')
	for char in 'abcdef':
		app.editor.event_generate('<KeyPress>',keysym=char)
		app.editor.event_generate('<KeyRelease>',keysym=char)
		app.update()
		for name in names:assert int(app.tk.call('image','width',name))>0
	assert not assignments
	assert [app.tk.splitlist(card.widget.cget('image'))[0] for card in cards]==names
	# Even redelivering the cached result should not configure the image again.
	for label,key,_ in cards:app.show_equation_result(label,app.render_result(key),app.active_tab)
	assert not assignments


def test_equation_draft_keeps_previous_preview_until_new_render_completes(app: Application) -> None:
	"""Verify equation draft keeps previous preview until new render completes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'$x$ and $y$')
	ready(app)
	other=app.preview_bindings[1].widget;other_image=str(other.cget('image'))
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	draft.request_preview();wait_for(app,lambda:bool(draft.preview.cget('image')))
	image=str(draft.preview.cget('image'))
	draft.code.delete('1.0','end');draft.code.insert('1.0','$x^2$')
	draft.request_preview()
	assert str(draft.preview.cget('image'))==image
	assert str(other.cget('image'))==other_image
	wait_for(app,lambda:draft.result is not None and draft.result.key==draft.key)
	assert str(other.cget('image'))==other_image


def test_image_owner_is_released_when_equation_widget_is_destroyed(app: Application) -> None:
	"""Verify image owner is released when equation widget is destroyed.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'$x$');ready(app)
	label=app.preview_bindings[0].widget;name=app.tk.splitlist(label.cget('image'))[0]
	assert label._equation_photo is not None
	app.photos.clear()
	app.source_mode.set(True);app.toggle_source();app.update();gc.collect()
	assert label._equation_photo is None
	assert name not in app.tk.splitlist(app.tk.call('image','names'))


@pytest.mark.parametrize('source',['$x$','$ x^2 $'])
def test_equation_editor_immediately_adopts_displayed_photo_without_rendering(app: Application,monkeypatch: pytest.MonkeyPatch,source: str) -> None:
	"""Verify equation editor adopts displayed photo without rendering.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	source : str
		Source text or source resource consumed by the operation.
	"""
	set_document(app,source);ready(app)
	card=app.preview_bindings[0];photo=card.widget._equation_photo;result=app.render_result(card.key)
	app.photos.clear();app.renderer.cache.clear()
	queues=[];monkeypatch.setattr(app,'queue_rendering',lambda:queues.append(1))
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	assert draft.result is result and draft.key==card.key
	assert draft.preview._equation_photo is photo
	assert app.tk.splitlist(draft.preview.cget('image'))==(str(photo),)
	assert draft.timer is None and not queues
	app.update();assert not queues
	submitted=[];monkeypatch.setattr(app.renderer,'request',lambda requests:submitted.extend(requests))
	app.previews.queue_rendering();assert not submitted
	draft.apply();assert app.draft is None and app.document.text==source


def test_nested_equation_editor_adopts_its_fragment_image(app: Application) -> None:
	"""Verify nested equation editor adopts its fragment image.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption: [Caption])[Body $y$]')
	app.open_component(app.document.index.figures[0].span);body=app.draft.body
	ready(app);card=body.preview_bindings[0];photo=card.widget._equation_photo
	body.open_equation(body.document.index.equations[0]);draft=body.draft
	assert draft.preview._equation_photo is photo and draft.key==card.key
	assert draft.timer is None


def test_cached_image_is_not_reused_for_changed_render_settings(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify cached image is not reused for changed render settings.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from dataclasses import replace
	set_document(app,'$x$');ready(app)
	old=app.preview_bindings[0].key;request=app.active_view.equation_request
	monkeypatch.setattr(app.active_view,'equation_request',lambda span,value=None:replace(request(span,value),background='#123456'))
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	assert not draft.preview.cget('image') and draft.timer is not None
	draft.request_preview();assert draft.key!=old
	wait_for(app,lambda:draft.result is not None and draft.result.key==draft.key)


def test_equation_edits_share_analysis_and_cancel_preview_timer(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify equation edits share analysis and cancel preview timer.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.components import equation as widgets
	set_document(app,'$x$');ready(app)
	calls=[];index=widgets.Index
	def analyze(*args: Any,**kwargs: Any) -> Any:
		"""Return the analyze for the equation stability GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			The analyze for the equation stability GUI.
		"""
		calls.append(1);return index(*args,**kwargs)
	monkeypatch.setattr(widgets,'Index',analyze)
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	assert len(calls)==1
	draft.code.delete('1.0','end');draft.code.insert('1.0','$x + 1$')
	draft.modified();timer=draft.timer
	assert draft.key is None and draft.preview_request is None
	draft.request_preview()
	assert len(calls)==2 and draft.timer is None
	assert timer not in app.tk.splitlist(app.tk.call('after','info'))
	app.update();assert len(calls)==2 and draft.timer is None


def test_unchanged_result_does_not_emit_preview_changed(app: Application) -> None:
	"""Handle changes to the test unchanged result does not emit preview.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'$x$');ready(app)
	card=app.preview_bindings[0];events=[]
	card.widget.bind('<<EquationPreviewChanged>>',lambda event:events.append(1),add=True)
	for _ in range(3):app.show_equation_result(card.widget,app.render_result(card.key),app.active_tab)
	app.update();assert not events
