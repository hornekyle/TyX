"""Display equations occupy full lines without changing document source."""
from __future__ import annotations
import os
import pytest
from tyx.ui.app import Application
from tyx.ui.components.layout import editor_content_width
from tests.ui.test_gui import app, set_document, wait_for


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


@pytest.mark.parametrize('prefix',['','Before '])
def test_folded_display_equation_fills_editor_and_wraps_following_text(app: Application, prefix: str) -> None:
	"""Verify folded display equation fills editor and wraps following text.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	prefix : str
		Leading content or identifier prefix retained by the operation.
	"""
	source=prefix+'$ x^2 $After'
	app.deiconify();set_document(app,source)
	frame=next(iter(app.editor.component_views())).widget
	wait_for(app,lambda: frame.preview_binding.populated and abs(frame.winfo_width()-(editor_content_width(app.editor)-4))<=2)
	after=app.editor.bbox(app.editor.widget_index(source.index('After')))
	assert after is not None and after[1]>=frame.winfo_y()+frame.winfo_height()
	if prefix:assert frame.winfo_y()>app.editor.bbox('1.0')[1]
	assert app.document.text==source and not app.document.dirty
	old=frame.winfo_width();app.geometry('720x650')
	wait_for(app,lambda: frame.winfo_width()<old and abs(frame.winfo_width()-(editor_content_width(app.editor)-4))<=2)
	assert app.document.text==source


def test_open_display_equation_wraps_instead_of_shrinking_after_prose(app: Application) -> None:
	"""Verify open display equation wraps instead of shrinking after prose.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();source='Before $ x $After';set_document(app,source)
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	wait_for(app,lambda: abs(draft.winfo_width()-(editor_content_width(app.editor)-4))<=2)
	after=app.editor.bbox(app.editor.widget_index(source.index('After')))
	assert after is not None and after[1]>=draft.winfo_y()+draft.winfo_height()
	assert draft.winfo_y()>app.editor.bbox('1.0')[1]
	app.cancel_equation();assert app.document.text==source


def test_inline_equation_stays_with_surrounding_prose(app: Application) -> None:
	"""Verify inline equation stays with surrounding prose.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();source='Before $x$After';set_document(app,source)
	frame=next(iter(app.editor.component_views())).widget
	wait_for(app,lambda: frame.preview_binding.populated)
	assert frame.winfo_width()<editor_content_width(app.editor)//2
	assert app.editor.dlineinfo('1.0')[1]==app.editor.dlineinfo(app.editor.widget_index(source.index('After')))[1]


def test_nested_body_display_equation_uses_local_editor_width(app: Application) -> None:
	"""Verify nested body display equation uses local editor width.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();source='#figure(caption:[Caption])[Before $ x $After] <fig>';set_document(app,source)
	app.open_component(app.document.index.figures[0].span);body=app.draft.body
	frame=next(iter(body.editor.component_views())).widget
	wait_for(app,lambda: frame.preview_binding.populated and abs(frame.winfo_width()-(editor_content_width(body.editor)-4))<=2)
	after=body.editor.bbox(body.editor.widget_index(body.document.text.index('After')))
	assert after is not None and after[1]>=frame.winfo_y()+frame.winfo_height()
	assert app.document.text==source


def test_folded_caption_display_equation_wraps_and_keeps_its_image(app: Application) -> None:
	"""Verify folded caption display equation wraps and keeps its image.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();source='#figure(caption:[Before $ x $After])[Body] <fig>';set_document(app,source)
	block=next(iter(app.editor.component_views())).widget
	caption=next(preview for preview in block.preview_sessions if 'Before' in preview.document.text)
	wait_for(app,lambda: bool(caption.editor.component_views()))
	frame=next(iter(caption.editor.component_views())).widget
	wait_for(app,lambda: frame.preview_binding.populated and abs(frame.winfo_width()-(editor_content_width(caption.editor)-4))<=2)
	after=caption.editor.bbox(caption.editor.widget_index(caption.document.text.index('After')))
	assert after is not None and after[1]>=frame.winfo_y()+frame.winfo_height()
	assert app.document.text==source


def test_surrounding_typing_preserves_display_equation_widget_and_image(app: Application) -> None:
	"""Verify surrounding typing preserves display equation widget and image.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Before $ x $After')
	frame=next(iter(app.editor.component_views())).widget
	wait_for(app,lambda: frame.preview_binding.populated)
	photo=frame.preview_binding.widget._equation_photo
	app.editor.insert('1.0','More ');app.update()
	assert next(iter(app.editor.component_views())).widget is frame
	assert frame.preview_binding.widget._equation_photo is photo
	assert abs(frame.winfo_width()-(editor_content_width(app.editor)-4))<=2


def test_display_equation_is_left_aligned_and_uses_its_background_preference(app: Application) -> None:
	"""Verify display equation is left aligned and uses its background preference.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Before $ x $After')
	frame=next(iter(app.editor.component_views())).widget;label=frame.preview_binding.widget
	wait_for(app,lambda: frame.preview_binding.populated)
	app.update_idletasks()
	assert str(label.cget('anchor'))=='w'
	assert str(label.cget('background'))==app.editor_colors['display_equation_background']
	assert label.winfo_x()==1 and label.winfo_width()==frame.winfo_width()-2
	assert frame.render_request.background==app.editor_colors['display_equation_background']


def test_nested_display_background_ignores_palette_background_changes(app: Application) -> None:
	"""Verify nested display background ignores palette background changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.editor_colors['equation_background']='#ccddaa'
	app.deiconify();set_document(app,'#figure(caption:[Before $ x $After])[Body] <fig>')
	block=next(iter(app.editor.component_views())).widget
	caption=next(preview for preview in block.preview_sessions if 'Before' in preview.document.text)
	wait_for(app,lambda: bool(caption.editor.component_views()))
	frame=next(iter(caption.editor.component_views())).widget;label=frame.preview_binding.widget
	wait_for(app,lambda: frame.preview_binding.populated)
	assert frame.cget('background')==app.editor_colors['display_equation_border'] and str(label.cget('background'))==app.editor_colors['display_equation_background']
	assert str(label.cget('anchor'))=='w'
	from tyx.ui.editor.colors import recolor_widget
	recolor_widget(frame);recolor_widget(label)
	assert frame.cget('background')==app.editor_colors['display_equation_border'] and str(label.cget('background'))==app.editor_colors['display_equation_background']


def test_display_draft_preview_uses_its_background_and_is_left_aligned(app: Application) -> None:
	"""Verify display draft preview uses its background and is left aligned.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'$ x $');app.open_equation(app.document.index.equations[0])
	draft=app.draft
	wait_for(app,lambda: draft.preview_request is not None)
	assert str(draft.preview.cget('background'))==app.editor_colors['display_equation_background'] and str(draft.preview.cget('anchor'))=='w'
	assert draft.preview_frame.pack_info()['fill']=='x' and draft.preview_request.background==app.editor_colors['display_equation_background']


def test_display_equation_has_a_gray_border_around_its_full_box(app: Application) -> None:
	"""Verify display equation has a gray border around its full box.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tkinter import ttk
	app.deiconify();set_document(app,'$ x $')
	frame=next(iter(app.editor.component_views())).widget;label=frame.preview_binding.widget
	wait_for(app,lambda: frame.preview_binding.populated)
	assert ttk.Style(frame).lookup(frame.cget('style'),'background')==app.editor_colors['display_equation_border']
	assert label.winfo_x()==1 and label.winfo_y()==1
	assert label.winfo_width()==frame.winfo_width()-2
	assert label.winfo_height()==frame.winfo_height()-2
	assert str(label.cget('background'))==app.editor_colors['display_equation_background']
