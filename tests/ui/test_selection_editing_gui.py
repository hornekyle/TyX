"""Keyboard paste and selected-text wrapping across editor field types."""
from __future__ import annotations
from dataclasses import replace
import os
import tkinter as tk
from tkinter import ttk
import pytest
from tyx.ui.app import Application
from tests.ui.test_gui import app, set_document, completion_draft


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def focus(app: Application, widget: tk.Text | ttk.Entry) -> None:
	"""Focus the selection editing GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	widget : tk.Text | ttk.Entry
		Widget to configure, inspect or associate with the operation.
	"""
	app.deiconify();app.update();widget.focus_force();app.update()


@pytest.mark.parametrize('kind',['main','source','equation','arguments','body'])
def test_keyboard_paste_replaces_selected_text(app: Application, kind: str) -> None:
	"""Verify keyboard paste replaces selected text.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	if kind in ('main','source'):
		set_document(app,'old words');widget=app.editor
		if kind=='source':app.source_mode.set(True);app.toggle_source()
	elif kind=='equation':widget,_=completion_draft(app,'$old words$')
	else:
		set_document(app,'#figure(caption:[Caption])[old words] <f>');app.open_component(app.document.index.figures[0].span)
		widget=app.draft.arguments_text if kind=='arguments' else app.draft.body.editor
		if kind=='arguments':widget.insert('1.0','old words')
	focus(app,widget)
	if kind=='equation':widget.tag_add('sel','1.1','1.10');widget.mark_set('insert','1.10')
	else:widget.tag_add('sel','1.0','end-1c');widget.mark_set('insert','end-1c')
	widget.clipboard_clear();widget.clipboard_append('replacement')
	widget.event_generate('<Control-v>');app.update()
	assert widget.get('1.0','end-1c')==('$replacement$' if kind=='equation' else 'replacement')


@pytest.mark.parametrize('opening,closing,keysym',[('(',')','parenleft'),('[',']','bracketleft'),('{','}','braceleft'),('"','"','quotedbl')])
def test_typing_an_opening_character_surrounds_selection(app: Application, opening: str, closing: str, keysym: str) -> None:
	"""Verify typing an opening character surrounds selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	opening : str
		Opening delimiter or beginning of the source construct.
	closing : str
		Closing delimiter or end of the source construct.
	keysym : str
		Test case keysym supplied to this regression check.
	"""
	set_document(app,'α selected');widget=app.editor;focus(app,widget)
	widget.tag_add('sel','1.0','end-1c');widget.event_generate('<KeyPress>',keysym=keysym);app.update()
	assert app.document.text==opening+'α selected'+closing
	assert widget.get('sel.first','sel.last')=='α selected'
	app.undo();assert app.document.text=='α selected'


def test_custom_pairs_and_disabled_wrapping_are_persistent(app: Application) -> None:
	"""Verify custom pairs and disabled wrapping are persistent.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.settings.preferences import Preferences
	app.preferences.update(editing=replace(app.preferences.snapshot().editing,bracket_pairs=('**',)))
	set_document(app,'words');widget=app.editor;focus(app,widget);widget.tag_add('sel','1.0','end-1c')
	widget.event_generate('<KeyPress>',keysym='asterisk');app.update()
	assert app.document.text=='*words*'
	assert Preferences(app.preferences.path).bracket_pairs==('**',)
	app.preferences.update(editing=replace(app.preferences.snapshot().editing,bracket_pairs=()))
	set_document(app,'words');widget.tag_add('sel','1.0','end-1c');widget.event_generate('<KeyPress>',keysym='parenleft');app.update()
	assert app.document.text=='('


def test_wrapping_preserves_folded_source_and_plain_equation_drafts(app: Application) -> None:
	"""Verify wrapping preserves folded source and plain equation drafts.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Text $x$');widget=app.editor;focus(app,widget);widget.select_all()
	widget.event_generate('<KeyPress>',keysym='bracketleft');app.update()
	assert app.document.text=='[Text $x$]'
	code,_=completion_draft(app,'$words$');focus(app,code);code.tag_add('sel','1.1','1.6')
	code.event_generate('<KeyPress>',keysym='parenleft');app.update()
	assert code.get('1.0','end-1c')=='$(words)$'
	code.edit_undo();assert code.get('1.0','end-1c')=='$words$'


def test_entry_paste_and_wrapping_replace_the_selection(app: Application) -> None:
	"""Verify entry paste and wrapping replace the selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	entry=ttk.Entry(app);entry.pack();app.shortcuts.install(entry);entry.insert(0,'old words');focus(app,entry)
	entry.selection_range(0,'end');entry.icursor('end');entry.clipboard_clear();entry.clipboard_append('new')
	entry.event_generate('<Control-v>');app.update();assert entry.get()=='new'
	entry.selection_range(0,'end');entry.event_generate('<KeyPress>',keysym='parenleft');app.update()
	assert entry.get()=='(new)'


def test_editing_preferences_save_custom_bracket_pairs(app: Application) -> None:
	"""Verify editing preferences save custom bracket pairs.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.show_preferences('Editing');app.update()
	dialog=next(widget for widget in app.winfo_children() if hasattr(widget,'bracket_pairs'))
	dialog.bracket_pairs.delete('1.0','end');dialog.bracket_pairs.insert('1.0','()\n**')
	dialog.apply();assert app.preferences.bracket_pairs==('()','**')
