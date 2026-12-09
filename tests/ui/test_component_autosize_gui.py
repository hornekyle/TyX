"""Open component editors fit all displayed content with one spare line."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import tkinter as tk


import math
from tkinter import font
import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark


def fits_text(widget: tk.Widget) -> Any:
	"""Return the fits text for the component autosize GUI.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.

	Returns
	-------
	object
		The fits text for the component autosize GUI.
	"""
	pixels=int(widget.tk.call(widget._w,'count','-update','-ypixels','1.0','end'))
	linespace=font.Font(root=widget,font=widget.cget('font')).metrics('linespace')
	return int(widget.cget('height'))==max(1,math.ceil(pixels/linespace))+1 and widget.yview()==(0.0,1.0)


@pytest.mark.parametrize('kind',['figure','command','equation'])
def test_open_fields_grow_shrink_and_fit_wrapping(app: Application,kind: str) -> None:
	"""Verify open fields grow shrink and fit wrapping.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	app.deiconify();app.geometry('1100x780');app.set_inline_commands(['note'])
	source={'figure':'#figure(caption:[Short caption])[Short body]',
		'command':'#note(title:"Title")[Short body]', 'equation':'$ x + 1 $'}[kind]
	set_document(app,source);app.open_component(app.document.index.components[0])
	draft=app.draft
	fields=[draft.code] if kind=='equation' else [draft.arguments_text,draft.body.editor]+([draft.caption.editor] if kind=='figure' else [])
	for widget in fields:
		wait_for(app,lambda:fits_text(widget))
		assert int(widget.cget('height'))<=3
		widget.delete('1.0','end');widget.insert('1.0','\n'.join(['A long line of editable text. '*8]*45))
		wait_for(app,lambda:fits_text(widget) and int(widget.cget('height'))>45)
		widget.delete('1.0','end');widget.insert('1.0','Short')
		wait_for(app,lambda:fits_text(widget) and int(widget.cget('height'))<=3)
	assert app.document.text==source  # All edits remain staged.


def test_open_body_reflows_after_width_and_zoom_changes(app: Application) -> None:
	"""Verify open body reflows after width and zoom changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.geometry('1100x780')
	set_document(app,'#figure(caption:[Caption])['+'Some wrapping body text. '*80+']')
	app.open_component(app.document.index.components[0]);widget=app.draft.body.editor
	wait_for(app,lambda:fits_text(widget));height=int(widget.cget('height'))
	app.geometry('800x780')
	wait_for(app,lambda:fits_text(widget) and int(widget.cget('height'))>height)
	app.set_zoom(150);wait_for(app,lambda:fits_text(widget))


def test_nested_equation_editor_height_is_included(app: Application) -> None:
	"""Verify nested equation editor height is included.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app,'#figure(caption:[Caption])[Before\n$ x^2 $\nAfter]')
	app.open_component(app.document.index.components[0]);session=app.draft.body
	session.open_component(session.document.index.equations[0])
	nested=session.draft
	nested.code.delete('1.0','end');nested.code.insert('1.0','$\n'+'x +\n'*40+'1\n$')
	wait_for(app,lambda:fits_text(nested.code) and fits_text(session.editor))
	assert session.editor.winfo_height()>nested.winfo_height()
