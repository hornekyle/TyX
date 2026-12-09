from __future__ import annotations
from typing import Any, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.services.rendering import Request


import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark


@pytest.mark.parametrize('source,where',[(
	'Before $x^2$ after\n','end'),('Before $x^2$ after\n','before'),('$x^2$ suffix','adjacent_after'),('Prefix $x^2$','adjacent_before'),('Text $frac(1,frac(x,y))$ '+'long text '*100,'end'),('= Title $x^2$ <h>\n','end'),('- Text $x^2$ after','end'),('/ Term $x^2$: definition','end'),('Text $x$ and $x$ end','end')])
def test_typing_on_equation_line_keeps_view_and_image(app: Application,monkeypatch: pytest.MonkeyPatch,source: str,where: Any) -> None:
	"""Verify typing on equation line keeps view and image.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	source : str
		Source text or source resource consumed by the operation.
	where : object
		Test case where supplied to this regression check.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,source)
	wait_for(app,lambda: app.preview_bindings and all(card.populated for card in app.preview_bindings));app.update()
	editor=app.editor;widget=editor.equation_widgets[0];label=app.preview_bindings[0].widget
	events=[]
	for event in ('<Map>','<Unmap>','<Destroy>'):
		widget.bind(event,lambda e:events.append(e.type),add=True)
	updates=[];original=label.configure
	queued=[];request_render=app.renderer.request
	def queue(requests: Iterable[Request]) -> Any:
		"""Queue the equation line GUI.

		Parameters
		----------
		requests : Iterable[Request]
			Test case requests supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		requests=list(requests);queued.extend(request.key for request in requests);return request_render(requests)
	monkeypatch.setattr(app.renderer,'request',queue)
	def configure(*args: Any,**kw: Any) -> Any:
		"""Configure the equation line GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kw : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if 'image' in kw:updates.append(kw['image'])
		return original(*args,**kw)
	monkeypatch.setattr(label,'configure',configure)
	request=widget.render_request
	position={'end':len(source.rstrip('\n')),'before':2,'adjacent_before':source.index('$'),'adjacent_after':source.rindex('$')+1}[where]
	editor.focus_force();editor.mark_set('insert',editor.widget_index(position))
	for char in 'abcdef':
		editor.event_generate('<KeyPress>',keysym=char);editor.event_generate('<KeyRelease>',keysym=char);app.update()
		assert editor.equation_widgets[0] is widget
	assert widget.render_request is request
	assert not updates
	assert request.key not in queued
	assert not events,events


def test_same_line_structural_edits_keep_equation_but_math_change_updates_it(app: Application) -> None:
	"""Verify same line structural edits keep equation but math change updates it.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'Before $x$ after $y$ end')
	wait_for(app,lambda: all(card.populated for card in app.preview_bindings));app.update()
	first,second=app.editor.equation_widgets
	image=str(app.preview_bindings[1].widget.cget('image'))
	for value in ('#strong[', 'styled', ']', '\n', '@unknown ', '`raw` '):
		app.editor.insert(app.editor.widget_index(0),value);app.update()
		assert app.editor.equation_widgets==[first,second]
	app.open_equation(first.source_span);draft=app.draft
	draft.code.delete('1.0','end');draft.code.insert('1.0','$x^2$');draft.request_preview()
	wait_for(app,lambda: draft.key in app.renderer.cache)
	draft.apply();wait_for(app,lambda: all(card.populated for card in app.preview_bindings));app.update()
	assert '$x^2$' in app.document.text
	assert app.editor.equation_widgets[0] is not first
	assert app.editor.equation_widgets[1] is second
	assert str(app.preview_bindings[1].widget.cget('image'))==image


@pytest.mark.parametrize('field',['caption','body'])
def test_nested_editors_keep_same_line_equations_mapped(app: Application,field: Any) -> None:
	"""Verify nested editors keep same line equations mapped.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	field : object
		Test case field supplied to this regression check.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'#figure(caption:[Caption $x$ text])[Body $y$ text]')
	app.open_component(app.document.index.figures[0].span);app.update()
	session=getattr(app.draft,field);editor=session.editor
	wait_for(app,lambda: session.preview_bindings and all(card.populated for card in session.preview_bindings));app.update()
	widget=editor.equation_widgets[0];events=[]
	widget.bind('<Unmap>',lambda e:events.append('hidden'),add=True)
	editor.mark_set('insert',editor.widget_index(session.document.text.rindex('$')+1));editor.focus_force()
	for value in ('a','#strong[', 'b',']'):
		editor.insert('insert',value);app.update()
		assert editor.equation_widgets[0] is widget
	assert not events
