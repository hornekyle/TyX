"""Monospaced command styling and icons throughout custom dialogs and prompts."""
from __future__ import annotations
from typing import Any, Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


import tkinter as tk
from tkinter import ttk,font
from tests.ui.test_gui import app,set_document,pytestmark
from tyx.ui.dialogs.prompts import MessageDialog, StringDialog, ColorDialog, messagebox, simpledialog, colorchooser
from tyx.ui.dialogs.files import FileDialog


def buttons(widget: tk.Widget) -> Iterator[Any]:
	for child in widget.winfo_children():
		if isinstance(child,ttk.Button):yield child
		yield from buttons(child)


def assert_icons(window: tk.Misc) -> None:
	found=list(buttons(window));assert found
	assert all(button.cget('image') for button in found)
	assert all(str(button.cget('compound'))=='left' for button in found)


def test_commands_use_configured_monospace_font_after_fonts_and_zoom(app: Application) -> None:
	set_document(app,'Text #strong[body] and `raw`')
	def check() -> None:
		command=font.Font(root=app,font=app.editor.tag_cget('typst_command','font'))
		assert command.metrics('fixed')
		assert command.actual()['size']==app.active_tab.fonts['raw'].actual()['size']
		assert command.actual()['weight']=='bold'
		assert app.editor.tag_cget('typst_command','foreground')=='#d62728'
	check()
	dialog=app.show_preferences('Fonts');dialog.font_vars['raw']['size'].set('14')
	assert dialog.apply(True);check()
	app.set_zoom(200);check()
	assert app.document.text=='Text #strong[body] and `raw`'


def test_preferences_help_and_file_buttons_have_icons(app: Application,tmp_path: Path) -> None:
	preferences=app.show_preferences();assert_icons(preferences);preferences.destroy()
	help=app.help();assert_icons(help);help.destroy()
	for options in ({},{'save':True},{'directory':True}):
		dialog=FileDialog(app,initialdir=tmp_path,**options)
		assert_icons(dialog);dialog.destroy()


def test_prompt_buttons_results_and_nested_grab_restore(app: Application) -> None:
	preferences=app.show_preferences()
	message=MessageDialog(preferences,'Confirm','Save changes?',[('Yes','yes'),('No','no'),('Cancel','cancel')],cancel_value=None)
	assert_icons(message)
	app.after(50,lambda:message.choose('no'))
	message.show()
	assert message.result == 'no'
	assert app.grab_current() is preferences
	prompt=StringDialog(preferences,'Label','New label:','initial')
	assert_icons(prompt)
	app.after(50,prompt.accept)
	prompt.show()
	assert prompt.result=='initial'
	assert app.grab_current() is preferences
	preferences.destroy()


def test_color_dialog_icons_hex_rgb_and_cancel(app: Application) -> None:
	dialog=ColorDialog(app,'Color','#112233');assert_icons(dialog)
	app.after(50,dialog.accept)
	dialog.show()
	assert dialog.result==((17,34,51),'#112233')
	dialog=ColorDialog(app,'Color','#ffffff')
	app.after(50,dialog.cancel)
	dialog.show()
	assert dialog.result==(None,None)


def test_compatibility_prompt_apis_return_existing_types(app: Application) -> None:
	def finish(value: str) -> None:
		for widget in app.winfo_children():
			if isinstance(widget,MessageDialog):widget.choose(value)
	app.after(50,lambda:finish('cancel'))
	assert messagebox.askyesnocancel('Save','Save?',parent=app) is None
	app.after(50,lambda:finish('yes'))
	assert messagebox.askyesno('Replace','Replace?',parent=app,default='no') is True
	app.after(50,lambda:finish('ok'))
	assert messagebox.showinfo('Saved','Saved.',parent=app)=='ok'
