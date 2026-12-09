"""Insert configured empty commands through the main toolbar menu."""
from __future__ import annotations
import os
import pytest
from tyx.ui.app import Application
from tests.ui.test_gui import app, set_document


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def test_toolbar_menu_inserts_at_cursor_and_undoes_once(app: Application) -> None:
	"""Verify toolbar menu inserts at cursor and undoes once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['warning','package.note'])
	set_document(app,'Before after');app.deiconify();app.update()
	editor=app.editor;editor.focus_force();editor.mark_set('insert','1.7');app.update()
	app.toolbar_buttons['Inline command'].invoke();app.update()
	menu=app.layout_builder.inline_command_menu
	assert [menu.entrycget(index,'label') for index in range(menu.index('end')+1)]==['#warning','#package.note']
	menu.invoke(1);app.update()
	assert app.document.text=='Before #package.note()[]after'
	assert app.document.index.custom_commands[0].arguments_value==''
	assert app.document.text[app.document.index.custom_commands[0].body.start:app.document.index.custom_commands[0].body.end]==''
	app.undo();assert app.document.text=='Before after'


def test_menu_uses_current_preferences_and_handles_an_empty_list(app: Application) -> None:
	"""Verify menu uses current preferences and handles an empty list.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();app.editor.focus_force()
	app.set_inline_commands(['first']);app.toolbar_buttons['Inline command'].invoke()
	menu=app.layout_builder.inline_command_menu;assert menu.entrycget(0,'label')=='#first';menu.unpost()
	app.set_inline_commands(['second']);app.toolbar_buttons['Inline command'].invoke()
	menu=app.layout_builder.inline_command_menu;assert menu.entrycget(0,'label')=='#second';menu.unpost()
	app.set_inline_commands([]);app.toolbar_buttons['Inline command'].invoke()
	menu=app.layout_builder.inline_command_menu
	assert menu.entrycget(0,'state')=='disabled'
	menu.unpost();assert app.document.text==''


def test_toolbar_inserts_in_a_staged_body_without_applying_the_parent(app: Application) -> None:
	"""Verify toolbar inserts in a staged body without applying the parent.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note']);set_document(app,'#figure(caption:[Caption])[Body] <fig>')
	app.open_component(app.document.index.figures[0].span);app.deiconify();app.update()
	body=app.draft.body;body.editor.focus_force();body.editor.mark_set('insert','end-1c');app.update()
	app.toolbar_buttons['Inline command'].invoke();app.layout_builder.inline_command_menu.invoke(0);app.update()
	assert body.document.text=='Body#note()[]'
	assert app.document.text=='#figure(caption:[Caption])[Body] <fig>'
	body.undo_local();assert body.document.text=='Body'


def test_toolbar_preserves_source_view_and_selection_replacement(app: Application) -> None:
	"""Verify toolbar preserves source view and selection replacement.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note']);set_document(app,'replace this')
	app.source_mode.set(True);app.toggle_source();app.deiconify();app.update()
	editor=app.editor;editor.focus_force();editor.tag_add('sel','1.0','1.7');app.update()
	app.toolbar_buttons['Inline command'].invoke();app.layout_builder.inline_command_menu.invoke(0);app.update()
	assert app.document.text=='#note()[] this' and app.source_mode.get()
	app.undo();assert app.document.text=='replace this'


@pytest.mark.parametrize('mode',['icons','text','both'])
def test_inline_command_button_respects_toolbar_display_mode(app: Application, mode: str) -> None:
	"""Verify inline command button respects toolbar display mode.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	mode : str
		Selected operating or presentation mode.
	"""
	app.toolbar_display.set(mode);app.configure_toolbar(persist=False)
	button=app.toolbar_buttons['Inline command']
	assert bool(button.cget('text'))==(mode!='icons')
	assert bool(button.cget('image'))==(mode!='text')


def test_mouse_toolbar_click_inserts_into_focused_argument_field(app: Application) -> None:
	"""Verify mouse toolbar click inserts into focused argument field.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note']);set_document(app,'#figure(caption:[C], supplement:[Text])[Body] <f>')
	app.open_component(app.document.index.figures[0].span);app.deiconify();app.update()
	editor=app.draft.arguments_text;editor.focus_force();editor.mark_set('insert','end-1c');app.update()
	before=editor.get('1.0','end-1c');button=app.toolbar_buttons['Inline command']
	button.event_generate('<ButtonPress-1>',x=5,y=5);app.update()
	button.event_generate('<ButtonRelease-1>',x=5,y=5);app.update()
	assert app.layout_builder.inline_command_menu.surface is not None
	app.layout_builder.inline_command_menu.invoke(0);app.update()
	assert editor.get('1.0','end-1c')==before+'#note()[]'
	assert 'supplement:[Text]' in app.document.text
