"""Raw styling wins over enclosing styles without modifying source or drafts."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.editor.text import WritingText


from tkinter import font
from tests.ui.test_gui import app, set_document, wait_for, pytestmark
from tyx.ui.editor.fonts import resolve_family


def effective(editor: WritingText,index: Any,option: Any) -> Any:
	"""Return the effective for the raw fonts GUI.

	Parameters
	----------
	editor : WritingText
		Text editor that owns the source-to-display projection.
	index : object
		Index identifying the requested item or source position.
	option : object
		Test case option supplied to this regression check.

	Returns
	-------
	object
		The effective for the raw fonts GUI.
	"""
	value=editor.cget('font') if option=='font' else editor.cget('foreground')
	for tag in editor.tag_names(index):
		candidate=editor.tag_cget(tag,option)
		if candidate:value=candidate
	return value


def test_inline_raw_overrides_definition_term_font_and_color(app: Application) -> None:
	"""Verify inline raw overrides definition term font and color.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='/ Term `literal`: Definition\n= Heading `code`\n'
	set_document(app,source)
	for word in ('literal','code'):
		index=app.editor.widget_index(source.index(word))
		assert effective(app.editor,index,'foreground')=='#1f77b4'
		actual=font.Font(root=app,font=effective(app.editor,index,'font'))
		assert actual.metrics('fixed') and actual.actual()['weight']=='normal'
	assert app.document.text==source
	app.editor.decorate_lists()
	assert effective(app.editor,app.editor.widget_index(source.index('literal')),'foreground')=='#1f77b4'


def test_block_raw_colors_and_font_preferences_apply_to_existing_nested_fields(app: Application) -> None:
	"""Verify block raw colors and font settings apply to existing nested fields.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='#figure(caption:[/ Term `inline`: Caption])[```typst\n#not-a-command @not-a-reference\n```]'
	set_document(app,source)
	block=app.editor.figure_widgets[0]
	assert block.lower.editor.tag_cget('raw_block','foreground')=='#1f77b4'
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	dialog=app.show_preferences('Fonts')
	dialog.font_vars['heading']['family'].set('sans')
	dialog.font_vars['body']['family'].set('serif')
	dialog.font_vars['body']['size'].set('14')
	dialog.font_vars['raw']['family'].set('mono')
	dialog.font_vars['raw']['size'].set('12')
	dialog.color_vars['raw_inline'].set('#2233aa')
	dialog.color_vars['raw_block'].set('#3344bb')
	assert dialog.apply(True)
	assert app.draft is draft and app.document.text==source
	caption=draft.caption.editor;body=draft.body.editor
	assert caption.tag_cget('raw_inline','foreground')=='#2233aa'
	assert body.tag_cget('raw_block','foreground')=='#3344bb'
	assert app.active_tab.fonts['text'].actual()['family']==font.Font(root=app,family=resolve_family(app,'serif')).actual()['family']
	assert app.active_tab.fonts['text'].actual()['size']==14
	assert app.active_tab.fonts['raw'].metrics('fixed')
	assert app.active_tab.fonts['raw'].actual()['size']==12
	app.set_zoom(200)
	assert app.active_tab.fonts['raw'].actual()['size']==24
	index=caption.widget_index(caption.app.document.text.index('inline'))
	assert effective(caption,index,'foreground')=='#2233aa'


def test_font_defaults_and_new_tabs(app: Application) -> None:
	"""Verify font defaults and new tabs.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	assert app.active_tab.fonts['heading'].actual()['family']==font.Font(root=app,family=resolve_family(app,'sans')).actual()['family']
	assert app.active_tab.fonts['text'].actual()['family']==font.Font(root=app,family=resolve_family(app,'serif')).actual()['family']
	assert app.active_tab.fonts['raw'].metrics('fixed')
	dialog=app.show_preferences('Fonts')
	dialog.font_vars['body']['size'].set('16')
	assert dialog.apply(True)
	app.new()
	assert app.active_tab.fonts['text'].actual()['size']==16
