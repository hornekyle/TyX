"""Pixel-based scrolling remains uniform across oversized embedded editors."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.editor.text import WritingText


import os
from types import SimpleNamespace

import pytest
from tests.ui.test_gui import app, set_document
from tyx.ui.editor.scrolling import route_wheel, scroll_pixels, scroll_view, WHEEL_STEP, ARROW_STEP

pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def offset(editor: WritingText) -> Any:
	"""Return the offset for the scrolling.

	Parameters
	----------
	editor : WritingText
		Text editor that owns the source-to-display projection.

	Returns
	-------
	object
		The offset for the scrolling.
	"""
	pixels=editor.tk.call(editor._w,'count','-update','-ypixels','1.0','end')
	return editor.yview()[0]*int(pixels)


@pytest.mark.parametrize('kind',['figure','equation'])
def test_wheel_moves_fixed_pixels_inside_tall_inline_editor(app: Application,kind: str) -> None:
	"""Verify wheel moves fixed pixels inside tall inline editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	app.deiconify();app.geometry('900x520')
	component='#figure(caption:[Caption])['+'Body\n'*50+']' if kind=='figure' else '$' + 'x +\n' * 50 + 'y$'
	set_document(app,'Before\n'+component+'\n'+'After\n'*150)
	span=app.document.index.components[0]
	app.open_component(span);app.update()
	if kind=='figure':app.draft.body.editor.configure(height=45)
	else:
		app.draft.code.configure(height=45)
		app.draft.schedule_layout()
	app.update();app.editor.yview_moveto(0);app.update()
	assert app.draft.winfo_height()>app.editor.winfo_height()
	index=app.editor.widget_index(span.start)
	for i in range(5):
		before=app.editor.dlineinfo(index)[1]
		route_wheel(SimpleNamespace(widget=app.draft.heading,state=0,num=5),app,3)
		app.update()
		after=app.editor.dlineinfo(index)[1]
		assert abs((before-after)-WHEEL_STEP)<=1
	# Scrollbar arrows also avoid the oversized native display-line unit.
	before=offset(app.editor)
	scroll_view(app.editor,'scroll','1','units');app.update()
	assert abs(offset(app.editor)-before-ARROW_STEP)<=1


def test_small_wheel_deltas_and_direction_changes_are_pixel_based(app: Application) -> None:
	"""Verify small wheel deltas and direction changes are pixel based.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Line\n'*300)
	app.editor.yview_moveto(0);app.update()
	before=offset(app.editor)
	route_wheel(SimpleNamespace(widget=app.editor,state=0,num=None,delta=-30),app)
	app.update()
	assert abs(offset(app.editor)-before-WHEEL_STEP/4)<=1
	route_wheel(SimpleNamespace(widget=app.editor,state=0,num=None,delta=30),app)
	app.update()
	assert abs(offset(app.editor)-before)<=1


def test_partial_nested_scroll_bubbles_only_remaining_pixels(app: Application) -> None:
	"""Verify partial nested scroll bubbles only remaining pixels.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app,'#figure(caption:[Caption])['+'Body\n'*100+']\n'+'After\n'*100)
	app.open_component(app.document.index.figures[0].span);app.update()
	inner=app.draft.body.editor
	inner.yview_moveto(1);app.update();scroll_pixels(inner,-10);app.update()
	app.editor.yview_moveto(0);app.update()
	child_before,parent_before=offset(inner),offset(app.editor)
	route_wheel(SimpleNamespace(widget=inner,state=0,num=5),app,3);app.update()
	moved=offset(inner)-child_before+offset(app.editor)-parent_before
	assert abs(moved-WHEEL_STEP)<=2
	assert offset(app.editor)-parent_before>30
