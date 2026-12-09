"""Independent image backgrounds and bounding-box borders for equation types."""
from __future__ import annotations
from io import BytesIO
import os
from tkinter import ttk
import pytest
from PIL import Image, ImageColor
from tyx.ui.app import Application
from tests.ui.test_gui import app, set_document, wait_for


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def test_independent_equation_backgrounds_and_borders_apply_live(app: Application) -> None:
	"""Verify independent equation backgrounds and borders apply live.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'$x$\n$ y $')
	frames=[view.widget for view in app.editor.component_views()]
	wait_for(app,lambda:all(frame.preview_binding.populated for frame in frames))
	changes={'equation_background':'#aabbcc','display_equation_background':'#ddeeff','inline_equation_border':'#112233','display_equation_border':'#445566'}
	app.apply_editor_colors({**app.editor_colors,**changes})
	wait_for(app,lambda:all(frame.preview_binding.populated for frame in frames))
	for frame,background,border in ((frames[0],'#aabbcc','#112233'),(frames[1],'#ddeeff','#445566')):
		label=frame.preview_binding.widget
		assert frame.render_request.background==background and str(label.cget('background'))==background
		assert ttk.Style(frame).lookup(frame.cget('style'),'background')==border
		result=app.renderer.cache[frame.preview_binding.key]
		with Image.open(BytesIO(result.png)) as image:assert image.convert('RGB').getpixel((0,0))==ImageColor.getrgb(background)
	keys=[frame.preview_binding.key for frame in frames]
	app.apply_editor_colors({**app.editor_colors,'inline_equation_border':'#abcdef','display_equation_border':'#fedcba'});app.update()
	assert [frame.preview_binding.key for frame in frames]==keys
	assert ttk.Style(frames[0]).lookup(frames[0].cget('style'),'background')=='#abcdef'
	assert ttk.Style(frames[1]).lookup(frames[1].cget('style'),'background')=='#fedcba'


def test_nested_equations_use_their_distinct_palette_roles(app: Application) -> None:
	"""Verify nested equations use their distinct palette roles.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.apply_editor_colors({**app.editor_colors,'equation_background':'#ddeebb','display_equation_background':'#bbddee','inline_equation_border':'#123456','display_equation_border':'#654321'})
	app.deiconify();set_document(app,'#figure(caption:[$x$ and $ y $])[Body] <f>')
	block=next(iter(app.editor.component_views())).widget
	caption=next(preview for preview in block.preview_sessions if '$x$' in preview.document.text)
	wait_for(app,lambda:len(caption.editor.component_views())==2)
	frames=[view.widget for view in caption.editor.component_views()]
	wait_for(app,lambda:all(frame.preview_binding.populated for frame in frames))
	assert frames[0].cget('background')=='#123456' and frames[1].cget('background')=='#654321'
	assert str(frames[0].preview_binding.widget.cget('background'))=='#ddeebb'
	assert str(frames[1].preview_binding.widget.cget('background'))=='#bbddee'


def test_draft_background_and_border_follow_equation_mode(app: Application) -> None:
	"""Verify draft background and border follow equation mode.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.apply_editor_colors({**app.editor_colors,'equation_background':'#aabbcc','display_equation_background':'#ccddee','inline_equation_border':'#112233','display_equation_border':'#334455'})
	app.deiconify();set_document(app,'$ x $');app.open_equation(app.document.index.equations[0]);draft=app.draft
	wait_for(app,lambda:draft.preview_request is not None)
	assert draft.preview_request.background=='#ccddee' and str(draft.preview.cget('background'))=='#ccddee'
	assert ttk.Style(draft).lookup(draft.preview_frame.cget('style'),'background')=='#334455'
	draft.code.delete('1.0','end');draft.code.insert('1.0','$x$')
	wait_for(app,lambda:not draft.display_equation and draft.preview_request is not None and draft.preview_request.background=='#aabbcc')
	assert str(draft.preview.cget('background'))=='#aabbcc'
	assert ttk.Style(draft).lookup(draft.preview_frame.cget('style'),'background')=='#112233'


def test_colors_preferences_expose_all_equation_roles(app: Application) -> None:
	"""Verify colors preferences expose all equation roles.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Colors')
	for role in ('equation_background','display_equation_background','inline_equation_border','display_equation_border'):
		assert role in dialog.color_vars
	dialog.destroy()
