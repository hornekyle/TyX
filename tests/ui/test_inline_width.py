"""Indented inline components must fit their containing text viewport."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.editor.text import WritingText
	import tkinter as tk


import os
import pytest
from tests.ui.test_gui import app,set_document,wait_for

pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def fits(widget: tk.Widget,editor: WritingText) -> Any:
	"""Return the fits for the inline width.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	editor : WritingText
		Text editor that owns the source-to-display projection.

	Returns
	-------
	object
		The fits for the inline width.
	"""
	inset=sum(editor.winfo_pixels(editor.cget(option)) for option in ('padx','borderwidth','highlightthickness'))
	return widget.winfo_ismapped() and widget.winfo_rootx()+widget.winfo_width()<=editor.winfo_rootx()+editor.winfo_width()-inset


@pytest.mark.parametrize('kind',['equation','inline_equation','figure','command'])
def test_indented_open_component_stops_at_right_boundary(app: Application,kind: str) -> None:
	"""Verify indented open component stops at right boundary.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	app.deiconify();app.geometry('1100x780')
	app.set_inline_commands(['note'])
	definition={'equation':'$ x^2 + y^2 $','inline_equation':'$x^2$','figure':'#figure(caption:[Caption])[Body]','command':'#note(title: "Title")[Body]'}[kind]
	source='  + Parent item\n      '+definition+'\n  + Next item'
	set_document(app,source)
	app.open_component(app.document.index.components[0])
	draft=app.draft
	wait_for(app,lambda:fits(draft,app.editor))
	inset=sum(app.editor.winfo_pixels(app.editor.cget(option)) for option in ('padx','borderwidth','highlightthickness'))
	assert draft.winfo_x()>inset+2
	width=draft.winfo_width()
	app.geometry('900x780')
	wait_for(app,lambda:fits(draft,app.editor) and draft.winfo_width()<width)
	app.set_zoom(180)
	wait_for(app,lambda:fits(draft,app.editor))
	assert app.document.text==source


def test_folded_blocks_refit_after_indentation_changes_without_replacing_them(app: Application) -> None:
	"""Verify folded blocks refit after indentation changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='  - #figure(caption:[A caption that wraps in the available space])[Body]'
	set_document(app,source)
	block=app.editor.figure_widgets[0]
	wait_for(app,lambda:fits(block,app.editor))
	old_width=block.winfo_width()
	app.editor.insert('1.0','        ')
	wait_for(app,lambda:fits(block,app.editor) and block.winfo_width()<old_width)
	assert app.editor.figure_widgets[0] is block
	assert block.preview_width==block.winfo_width()-2


def test_nested_editors_fit_their_own_right_boundaries(app: Application) -> None:
	"""Verify nested editors fit their own right boundaries.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.geometry('1250x850')
	set_document(app,'#figure(caption:[Caption])[Text\n  - Item\n      $ x^2 $\n]')
	app.open_component(app.document.index.figures[0].span)
	outer=app.draft
	wait_for(app,lambda:fits(outer,app.editor))
	body=outer.body
	body.open_equation(body.document.index.equations[0])
	wait_for(app,lambda:fits(body.draft,body.editor))
	app.geometry('1000x850')
	wait_for(app,lambda:fits(outer,app.editor) and fits(body.draft,body.editor))
