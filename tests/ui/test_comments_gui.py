"""Gray monospace comments override command/markup styles on every surface."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import tkinter as tk


from tkinter import font
from tests.ui.test_gui import app,set_document,pytestmark
from tests.ui.test_raw_fonts_gui import effective
from tyx.settings.preferences import Preferences


def assert_comment(widget: tk.Widget,offset: int) -> None:
	"""Return the assert comment for the comments GUI.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	offset : int
		Python character offset in the source text.
	"""
	index=widget.widget_index(offset) if hasattr(widget,'widget_index') else f'1.0+{offset}c'
	assert 'comment' in widget.tag_names(index)
	assert effective(widget,index,'foreground')==widget._root().editor_colors['comment']
	assert font.Font(root=widget,font=effective(widget,index,'font')).metrics('fixed')


def test_comments_override_commands_and_follow_live_edits(app: Application) -> None:
	"""Verify comments override commands and follow live edits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='#for x in (1,) { /* body comment */ [#x] }\n// Last comment\nNormal'
	set_document(app,source)
	for word in ('body comment','Last comment'):assert_comment(app.editor,source.index(word))
	assert 'comment' not in app.editor.tag_names(app.editor.widget_index(source.index('Normal')))
	app.editor.insert(app.editor.widget_index(source.index('body comment')),'new ');app.update()
	assert_comment(app.editor,app.document.text.index('new body comment'))


def test_comment_color_preferences_preview_persistence_and_source_view(app: Application) -> None:
	"""Verify comment color preferences preview persistence and source view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'// comment\nNormal')
	dialog=app.show_preferences('Colors')
	assert dialog.color_tree.item('comment','text')=='Comment'
	dialog.color_vars['comment'].set('#556677');assert dialog.apply(True)
	assert Preferences(app.preferences.path).editor_colors['comment']=='#556677'
	assert_comment(app.editor,3)
	app.source_mode.set(True);app.toggle_source();assert_comment(app.editor,3)


def test_comments_in_folded_and_open_fields(app: Application) -> None:
	"""Verify comments in folded and open fields.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note'])
	source='#figure(caption:[/* caption comment */Caption], /* args comment */ placement: top)[/* body comment */Body]'
	set_document(app,source)
	block=app.editor.figure_widgets[0]
	assert_comment(block.upper.editor,block.upper.document.text.index('caption comment'))
	assert_comment(block.lower.editor,block.lower.document.text.index('body comment'))
	app.open_component(app.document.index.figures[0].span);draft=app.draft
	assert_comment(draft.caption.editor,draft.caption.document.text.index('caption comment'))
	assert_comment(draft.body.editor,draft.body.document.text.index('body comment'))
	assert_comment(draft.arguments_text,draft.arguments_text.get('1.0','end-1c').index('args comment'))


def test_strings_raw_and_urls_are_not_comments(app: Application) -> None:
	"""Verify strings raw and URLs are not comments.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='#let x = "// literal"\n`// raw`\nhttps://example.org/a//b\n// real'
	set_document(app,source)
	for word in ('literal','raw','example'):
		assert 'comment' not in app.editor.tag_names(app.editor.widget_index(source.index(word)))
	assert_comment(app.editor,source.index('real'))
