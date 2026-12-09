"""Verify keypad Enter follows the Return binding chain once.

Keypad Enter follows the complete Return binding chain once, with
modifiers.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import tkinter as tk


from tkinter import ttk
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.dialogs.prompts import StringDialog
from tyx.ui.dialogs.files import FileDialog


def press(app: Application,widget: tk.Widget,state: int=0) -> None:
	"""Press the keypad enter GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	state : int, optional
		State to inspect, store or apply.
	"""
	app.deiconify();widget.focus_force();app.update()
	widget.event_generate('<KeyPress>',keysym='KP_Enter',state=state)
	app.update()


def test_keypad_enter_inserts_one_newline_in_document(app: Application) -> None:
	"""Verify keypad enter inserts one newline in document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Text');app.editor.mark_set('insert','end-1c')
	press(app,app.editor)
	app.editor.event_generate('<KeyRelease>',keysym='KP_Enter');app.update()
	assert app.document.text=='Text\n'


def test_keypad_press_release_preserve_shift_and_lock_state(app: Application) -> None:
	"""Verify keypad press release preserve shift and lock state.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	entry=ttk.Entry(app);entry.pack();events=[]
	entry.bind('<Shift-Return>',lambda e:events.append(('press',e.keysym,e.state)))
	entry.bind('<KeyRelease-Return>',lambda e:events.append(('release',e.keysym,e.state)))
	press(app,entry,state=1|16)
	entry.event_generate('<KeyRelease>',keysym='KP_Enter',state=1|16);app.update()
	assert events==[('press','Return',17),('release','Return',17)]


def test_control_keypad_enter_applies_equation(app: Application) -> None:
	"""Verify control keypad enter applies equation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'$x$');app.open_equation(app.document.index.equations[0]);app.update()
	draft=app.draft;draft.code.delete('1.0','end');draft.code.insert('1.0','$y$')
	draft.request_preview();wait_for(app,lambda:app.render_result(draft.key) is not None)
	press(app,draft.code,state=4)
	assert app.draft is None and app.document.text=='$y$'


def test_keypad_enter_accepts_prompt_once(app: Application) -> None:
	"""Verify keypad enter accepts prompt once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=StringDialog(app,'Test','Value:','answer');dialog.deiconify()
	errors=[];app.report_callback_exception=lambda *args:errors.append(args)
	press(app,dialog.entry)
	assert dialog.result=='answer' and not dialog.winfo_exists() and not errors


def test_remapped_return_also_disables_old_keypad_binding(app: Application) -> None:
	"""Verify remapped return also disables old keypad binding.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.shortcuts.configure({**app.shortcuts.values,'prompt_accept':'<F6>'})
	dialog=StringDialog(app,'Test','Value:','answer');dialog.deiconify()
	press(app,dialog.entry)
	assert dialog.winfo_exists()
	dialog.entry.event_generate('<KeyPress>',keysym='F6');app.update()
	assert not dialog.winfo_exists() and dialog.result=='answer'


def test_keypad_enter_accepts_file_dialog(app: Application,tmp_path: Path) -> None:
	"""Verify keypad enter accepts file dialog.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'notes.typ';path.write_text('Text')
	dialog=FileDialog(app,initialdir=tmp_path);dialog.deiconify()
	wait_for(app,lambda:not dialog.busy)
	dialog.filename.set(path.name)
	press(app,dialog.name_entry)
	assert dialog.result==str(path) and not dialog.winfo_exists()


def test_keypad_enter_selects_native_combobox_popup_item(app: Application) -> None:
	"""Verify keypad enter selects native combobox popup item.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	combo=ttk.Combobox(app,values=('one','two'),state='readonly');combo.pack()
	app.deiconify();combo.focus_force();app.update()
	app.tk.call('ttk::combobox::Post',str(combo));app.update()
	pop=app.tk.call('ttk::combobox::PopdownWindow',str(combo));listing=str(pop)+'.f.l'
	app.tk.call(listing,'selection','clear',0,'end');app.tk.call(listing,'selection','set',1)
	app.tk.call(listing,'activate',1);app.tk.call('focus','-force',listing)
	app.tk.call('event','generate',listing,'<KeyPress>','-keysym','KP_Enter');app.update()
	assert combo.get()=='two'
