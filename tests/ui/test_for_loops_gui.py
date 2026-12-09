"""Loop formatting spans the complete expression in writing and source views."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.editor.highlighting import highlight_commands


@pytest.mark.parametrize('loop',[
	'#for x in range(2) {\n  [😀 Value #x]\n}',
	'#for (key, value) in (a: 1) [#key: #value]',
	'#for x in range(2) [#for y in (" ] ",) { [#x #y] }]',
])
def test_whole_loop_and_only_loop_has_command_style(app: Application,loop: Any) -> None:
	"""Verify whole loop and only loop has command style.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	loop : object
		Test case loop supplied to this regression check.
	"""
	source='Before. '+loop+' After.'
	set_document(app,source)
	for offset in range(source.index('#for'),source.index(' After.')):
		assert 'typst_command' in app.editor.tag_names(app.editor.widget_index(offset))
	assert 'typst_command' not in app.editor.tag_names(app.editor.widget_index(source.index('After.')))


def test_loop_styling_updates_after_body_edits(app: Application) -> None:
	"""Verify loop styling updates after body edits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#for x in range(2) { [#x] } Tail')
	offset=app.document.text.index(' }')
	app.editor.insert(app.editor.widget_index(offset),'\n  [More output]\n')
	app.update()
	text=app.document.text
	assert 'typst_command' in app.editor.tag_names(app.editor.widget_index(text.index('More output')))
	assert 'typst_command' not in app.editor.tag_names(app.editor.widget_index(text.index('Tail')))


def test_for_in_inline_argument_editor(app: Application) -> None:
	"""Verify for in inline argument editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note']);set_document(app,'#note(title:"Title")[Body]')
	app.open_component(app.document.index.components[0]);field=app.draft.arguments_text
	source='value: for x in range(2) { [#x] }, other: 1'
	field.delete('1.0','end');field.insert('1.0',source);app.update()
	wait_for(app,lambda:app.draft.arguments_highlight_timer is None)
	for offset in range(source.index('for'),source.index(', other')):
		assert 'typst_command' in field.tag_names(f'1.0+{offset}c')
	assert 'typst_command' not in field.tag_names(f"1.0+{source.index('other')}c")
