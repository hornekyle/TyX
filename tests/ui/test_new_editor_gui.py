"""Exercise spelling overlays, contextual shortcuts and selection indentation."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


import tkinter as tk
from tests.ui.test_gui import app, set_document, wait_for, pytestmark


def test_live_squiggles_correct_and_undo(app: Application) -> None:
	"""Verify live squiggles correct and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	if 'en_US' not in app.spell_service.languages:
		import pytest;pytest.skip('No native dictionary')
	app.deiconify();app.spell_language='en_US'
	set_document(app,'Hello mispellled $baddmath$ #let baddcode = 1\n')
	overlay=app.editor.spelling
	wait_for(app,lambda:bool(overlay.mistakes))
	assert [item[2] for item in overlay.mistakes]==['mispellled']
	wait_for(app,lambda:bool(overlay.canvases))
	assert all(c.find_all() for c in overlay.canvases)
	overlay.correct(overlay.mistakes[0],'misspelled')
	assert app.document.text.startswith('Hello misspelled ')
	app.undo();assert app.document.text.startswith('Hello mispellled ')
	app.toggle_spelling();app.update()
	assert not overlay.mistakes and not overlay.canvases


def test_tab_preserves_selection_and_undo(app: Application) -> None:
	"""Verify tab preserves selection and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'α first\n  second\nthird')
	editor=app.editor;editor.focus_force();app.update()
	editor.tag_add('sel','1.2','3.0')
	editor.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert app.document.text=='\tα first\n\t  second\nthird'
	editor.event_generate('<KeyPress>',keysym='Tab',state=1);app.update()
	assert app.document.text=='α first\n  second\nthird'
	app.undo();assert app.document.text.startswith('\tα first')
	app.undo();assert app.document.text=='α first\n  second\nthird'


def test_nested_field_tab_and_raw_equation_undo(app: Application) -> None:
	"""Verify nested field tab and raw equation undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'#figure(caption: [Caption])[Body]')
	app.open_component(app.document.index.components[0]);app.update()
	caption=app.draft.sessions[0];editor=caption.editor
	editor.focus_force();app.update();editor.tag_add('sel','1.0','end-1c')
	editor.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert caption.document.text.startswith('\t')
	app.undo();assert caption.document.text=='Caption'
	app.cancel_equation();set_document(app,'$ x + y $')
	app.open_component(app.document.index.components[0]);app.update()
	code=app.draft.code;code.focus_force();app.update();original=code.get('1.0','end-1c')
	code.tag_add('sel','1.0','end-1c');code.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert code.get('1.0','end-1c')=='\t'+original
	code.event_generate('<KeyPress>',keysym='z',state=4);app.update()
	assert code.get('1.0','end-1c')==original
	code.event_generate('<KeyPress>',keysym='Escape');app.update();assert app.draft is None


def test_remap_disables_previous_keys_and_preserves_entry_typing(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify remap disables previous keys and preserves entry typing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();set_document(app,'Text')
	dialog=app.show_preferences('Keyboard shortcuts');app.update()
	dialog.shortcut_values['find']='<Control-g>'
	dialog.shortcut_values['indent']='<Control-i>'
	assert dialog.apply(True)
	calls=[];monkeypatch.setattr(app,'show_find',lambda:calls.append(True))
	editor=app.editor;editor.focus_force();app.update();editor.mark_set('insert','end-1c')
	editor.event_generate('<KeyPress>',keysym='h',state=4);app.update()
	assert calls==[] and app.document.text=='Text'
	editor.event_generate('<KeyPress>',keysym='g',state=4);app.update();assert calls==[True]
	editor.tag_add('sel','1.0','end-1c');editor.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert app.document.text=='Text'
	editor.event_generate('<KeyPress>',keysym='i',state=4);app.update();assert app.document.text=='\tText'


def test_markdown_help_readonly_and_bundled(app: Application) -> None:
	"""Verify markdown help readonly and bundled.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	window=app.help();app.update()
	assert window.text.cget('state')=='disabled'
	content=window.text.get('1.0','end-1c')
	assert 'Spell checking' in content and 'Keyboard shortcuts' in content
	assert '```' not in content and window.text.tag_ranges('h1')
	window.text.insert('1.0','Bad edit')
	assert window.text.get('1.0','end-1c')==content
	window.destroy()


def test_component_and_completion_shortcuts_can_be_remapped(app: Application) -> None:
	"""Verify component and completion shortcuts can be remapped.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.shortcuts.configure({**app.shortcuts.values,'apply_component':'<F6>','cancel_component':'<F7>','completion_accept':'<F8>'})
	app.deiconify();set_document(app,'$ x $')
	app.open_component(app.document.index.components[0]);app.update()
	code=app.draft.code;code.focus_force();app.update()
	from tests.ui.test_gui import type_completion
	code.mark_set('insert','1.2')
	type_completion(app,code,'\\alpha')
	code.event_generate('<KeyPress>',keysym='F8');app.update()
	assert 'α' in code.get('1.0','end-1c')
	code.insert('1.3',' ')
	wait_for(app,lambda:app.draft.result is not None and not app.draft.result.error)
	code.event_generate('<KeyPress>',keysym='Return',state=4);app.update();assert app.draft is not None
	code.event_generate('<KeyPress>',keysym='F6');app.update();assert app.draft is None
	assert 'α' in app.document.text
	app.open_component(app.document.index.components[0]);app.update()
	app.draft.code.focus_force();app.update()
	app.draft.code.event_generate('<KeyPress>',keysym='F7');app.update();assert app.draft is None


def test_find_field_space_backspace_and_raw_arguments_indent(app: Application) -> None:
	"""Verify find field space backspace and raw arguments indent.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'#figure(caption: [Caption])[Body]')
	app.show_find();app.update()
	entry=app.find_panel.find_entry;entry.focus_force();app.update()
	entry.insert(0,'a');entry.event_generate('<KeyPress>',keysym='space');app.update()
	assert app.find_panel.query.get()=='a '
	entry.event_generate('<KeyPress>',keysym='BackSpace');app.update()
	assert app.find_panel.query.get()=='a'
	app.find_panel.hide();app.open_component(app.document.index.components[0]);app.update()
	field=app.draft.arguments_text;field.focus_force();app.update()
	field.insert('1.0','kind: "image",\nplacement: top')
	field.tag_add('sel','1.0','end-1c');field.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert field.get('1.0','end-1c')=='\tkind: "image",\n\tplacement: top'

	field.event_generate('<KeyPress>',keysym='z',state=4);app.update()
	assert field.get('1.0','end-1c')=='kind: "image",\nplacement: top'
