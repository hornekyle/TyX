"""Emphasis preserves source, fonts, incremental edits and recursive editors."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import tkinter as tk


from tkinter import font
from tests.ui.test_gui import app,set_document,pytestmark


def face(widget: tk.Widget,offset: int) -> Any:
	"""Return the face for the emphasis GUI.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	offset : int
		Python character offset in the source text.

	Returns
	-------
	object
		The face for the emphasis GUI.
	"""
	position=widget.widget_index(offset);name=widget.cget('font')
	for tag in widget.tag_names(position):
		value=widget.tag_cget(tag,'font')
		if value:name=value
	return font.nametofont(name,root=widget).actual()


def test_bold_italic_combined_and_functions(app: Application) -> None:
	"""Verify bold italic combined and functions.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='*bold* _italic_ *_both_* #strong[strong] #emph[emph]'
	set_document(app,source)
	assert face(app.editor,source.index('bold'))['weight']=='bold'
	assert face(app.editor,source.index('italic'))['slant']=='italic'
	both=face(app.editor,source.index('both'))
	assert both['weight']=='bold' and both['slant']=='italic'
	assert face(app.editor,source.index('[strong]')+1)['weight']=='bold'
	assert face(app.editor,source.index('[emph]')+1)['slant']=='italic'
	assert app.editor.get('1.0','end-1c')==source and not app.document.dirty


def test_heading_term_and_raw_overrides(app: Application) -> None:
	"""Verify heading term and raw overrides.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='= *Title* _Slant_\n/ _Term_: Body\n*Text `raw`*'
	set_document(app,source)
	assert face(app.editor,source.index('Title'))['size']==app.active_tab.fonts['heading'].actual('size')
	assert face(app.editor,source.index('Slant'))['slant']=='italic'
	term=face(app.editor,source.index('Term'))
	assert term['weight']=='bold' and term['slant']=='italic'
	assert face(app.editor,source.index('raw'))==app.active_tab.fonts['raw'].actual()
	assert app.editor.tag_cget('definition_term','foreground')==app.editor_colors['lists']


def test_fast_typing_and_font_zoom_changes(app: Application) -> None:
	"""Verify fast typing and font zoom changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'_some words_')
	app.editor.insert(app.editor.widget_index(3),'new')
	assert app.document.plain_edit and face(app.editor,3)['slant']=='italic'
	app.preferences.save(editor_fonts={'body':dict(family='serif',size=14,weight='normal',slant='italic')})
	app.apply_editor_fonts()
	assert face(app.editor,3)['slant']=='roman'
	app.set_zoom(150);assert face(app.editor,3)['size']==21


def test_caption_and_recursive_body_editors(app: Application) -> None:
	"""Verify caption and recursive body editors.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='#figure(caption:[*Bold cap* _Italic cap_])[#strong[Body]]'
	set_document(app,source)
	caption=app.editor.figure_widgets[0].upper.editor
	assert face(caption,caption.app.document.text.index('Bold'))['weight']=='bold'
	assert face(caption,caption.app.document.text.index('Italic'))['slant']=='italic'
	app.open_component(app.document.index.figures[0].span);app.update()
	caption=app.draft.caption.editor;body=app.draft.body.editor
	assert face(caption,caption.app.document.text.index('Italic'))['slant']=='italic'
	assert face(body,body.app.document.text.index('Body'))['weight']=='bold'
	app.draft.cancel();assert app.document.text==source
