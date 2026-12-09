"""Verify context actions preserve selections and spelling entries.

Unified context actions preserve source selections and use flat spelling
entries.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import tkinter as tk


from types import SimpleNamespace
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.editor.spell_overlay import MarkedWord


def popup(app: Application, widget: tk.Widget | None=None, offset: int=0) -> Any:
	"""Popup the editor menu GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	widget : tk.Widget | None, optional
		Widget to configure, inspect or associate with the operation.
	offset : int, optional
		Python character offset in the source text.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	widget=widget or app.editor
	app.deiconify();widget.focus_force();app.update()
	index=widget.widget_index(offset) if hasattr(widget,'widget_index') else f'1.0+{offset}c'
	box=widget.bbox(index);assert box
	event=SimpleNamespace(x_root=widget.winfo_rootx()+box[0]+1,y_root=widget.winfo_rooty()+box[1]+1)
	widget.editor_menu.popup(event,index=index);app.update()
	return widget.editor_menu.menu


def labels(menu: Any) -> Any:
	"""Return the labels for the editor menu GUI.

	Parameters
	----------
	menu : object
		Menu receiving the generated actions or state updates.

	Returns
	-------
	object
		The labels for the editor menu GUI.
	"""
	return [item.get('label','') for item in menu.items if item['type']!='separator']


def test_cut_copy_paste_selection_and_undo_use_canonical_typst(app: Application) -> None:
	"""Verify cut copy paste selection and undo use canonical Typst.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='Before $x$ after'
	set_document(app,source)
	app.editor.tag_add('sel','1.0','end-1c')
	menu=popup(app)
	assert {'Cut','Copy','Paste','Undo','Redo','Select all','Find and replace…'}<=set(labels(menu))
	menu.invoke('Copy');assert app.clipboard_get()==source
	menu.invoke('Cut');assert app.document.text==''
	menu=popup(app);menu.invoke('Paste');assert app.document.text==source
	menu=popup(app);menu.invoke('Undo');assert app.document.text==''
	menu=popup(app);menu.invoke('Redo');assert app.document.text==source
	menu.unpost()


def test_spelling_suggestions_and_dictionary_actions_are_flat_partition(app: Application) -> None:
	"""Verify spelling suggestions and dictionary actions are flat partition.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'mispellled word')
	app.spell_enabled.set(True);app.spell_language='en_US'
	overlay=app.editor.spelling;overlay.document=app.document;overlay.language='en_US'
	app.editor.mark_set('test_first','1.0');app.editor.mark_set('test_last','1.10')
	record=MarkedWord(0,'test_first','test_last','mispellled',['misspelled','misspell'])
	overlay.records={0:record};overlay.mark_records={record.first:record,record.last:record}
	menu=popup(app,offset=3)
	assert labels(menu)[:2]==['misspelled','misspell']
	assert {'Ignore word for this session','Add to personal dictionary','Cut','Copy','Paste'}<=set(labels(menu))
	assert not any(item['type']=='cascade' for item in menu.items)
	menu.invoke('misspelled');assert app.document.text=='misspelled word'
	assert not menu.winfo_ismapped() and app.grab_current() is None


def test_reference_jump_and_folded_component_actions(app: Application) -> None:
	"""Verify reference jump and folded component actions.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='= Intro <intro>\nSee @intro.\nBefore $x+1$ after'
	set_document(app,source)
	menu=popup(app,offset=source.index('@intro')+2)
	assert menu.entrycget('Jump to definition','state')=='normal'
	menu.invoke('Jump to definition');app.update()
	assert app.editor.selection()==(source.index('<intro>'),source.index('<intro>')+len('<intro>'))
	app.editor.tag_remove('sel','1.0','end')
	menu=popup(app,offset=source.index('$'))
	assert 'Edit equation' in labels(menu) and 'Copy equation source' in labels(menu)
	menu.invoke('Copy equation source');assert app.clipboard_get()=='$x+1$'
	menu=popup(app,offset=source.index('$'));menu.invoke('Edit equation')
	assert app.draft and app.draft.value=='$x+1$'
	app.cancel_equation()


def test_plain_context_and_loading_state_disable_unavailable_actions(app: Application) -> None:
	"""Verify plain context and loading state disable unavailable actions.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Text @missing')
	app.clipboard_clear()
	menu=popup(app)
	assert menu.entrycget('Cut','state')==menu.entrycget('Copy','state')=='disabled'
	menu.unpost()
	menu=popup(app,offset=7)
	assert menu.entrycget('Jump to definition','state')=='disabled'
	menu.unpost()
	app.editor._projection_ready=False
	menu=popup(app)
	assert menu.entrycget('Paste','state')=='disabled'
	assert 'Jump to definition' not in labels(menu)
	menu.unpost();app.editor._projection_ready=True


def test_raw_equation_and_figure_body_fields_have_appropriate_context_menus(app: Application) -> None:
	"""Verify raw equation and figure body fields have appropriate context menus.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'$x$')
	app.open_equation(app.document.index.equations[0]);app.update()
	code=app.draft.code
	code.tag_add('sel','1.1','1.2')
	menu=popup(app,code,1)
	assert {'Cut','Copy','Paste','Select all'}<=set(labels(menu))
	menu.invoke('Copy');assert app.clipboard_get()=='x'
	menu.unpost();app.cancel_equation()
	set_document(app,'#figure(caption:[Caption])[Body prose]')
	app.open_component(app.document.index.figures[0].span);app.update()
	body=app.draft.body
	body.editor.tag_add('sel','1.0','1.4')
	menu=popup(app,body.editor)
	menu.invoke('Cut');assert body.document.text==' prose'
	assert app.document.text.endswith('[Body prose]')
	app.cancel_equation()


def test_clicking_rendered_figure_image_opens_context_without_unfolding(app: Application) -> None:
	"""Verify clicking rendered figure image opens context without unfolding.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption])[#rect(width:20pt,height:10pt)]')
	app.deiconify()
	block=app.editor.figure_widgets[0]
	wait_for(app,lambda:block.preview_binding.populated)
	block.lower.picture.event_generate('<Button-3>',x=5,y=5);app.update()
	assert app.draft is None
	menu=app.editor.editor_menu.menu
	assert menu and 'Edit figure' in labels(menu)
	menu.invoke('Edit figure');assert app.draft is not None
	app.cancel_equation()


def test_copy_and_cut_preserve_a_folded_object_at_end_of_document(app: Application) -> None:
	"""Verify copy and cut preserve a folded object at end of document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	for source in ('$x$', '#figure(caption:[Caption])[Body]'):
		set_document(app,source)
		menu=popup(app);menu.invoke('Select all')
		menu=popup(app);menu.invoke('Copy');assert app.clipboard_get()==source
		menu=popup(app);menu.invoke('Cut');assert app.document.text==''
		app.undo();assert app.document.text==source


def test_definition_in_include_opens_its_document(app: Application,tmp_path: Path) -> None:
	"""Verify definition in include opens its document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	child=tmp_path/'child.typ';main=tmp_path/'main.typ'
	child.write_text('= Included heading <child>\nText')
	main.write_text('#include "child.typ"\nSee @child.')
	app.open_path(main);app.update()
	wait_for(app,app.references_available)
	menu=popup(app,offset=app.document.text.index('@child')+2)
	menu.invoke('Jump to definition')
	wait_for(app,lambda:app.document.path==child and app.editor.selection() is not None)
	assert app.document.text[slice(*app.editor.selection())]=='<child>'


def test_keyboard_menu_shortcut_can_be_reconfigured(app: Application) -> None:
	"""Verify keyboard menu shortcut can be reconfigured.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Text')
	app.deiconify();app.editor.focus_force();app.update()
	app.editor.event_generate('<KeyPress>',keysym='F10',state=1);app.update()
	assert app.editor.editor_menu.menu.winfo_ismapped()
	app.editor.editor_menu.menu.unpost()
	app.shortcuts.configure({**app.shortcuts.values,'editor_context':'<F6>'})
	app.editor.focus_force();app.update()
	app.editor.event_generate('<KeyPress>',keysym='F10',state=1);app.update()
	assert not app.editor.editor_menu.menu.winfo_ismapped()
	app.editor.event_generate('<KeyPress>',keysym='F6');app.update()
	assert app.editor.editor_menu.menu.winfo_ismapped()
	app.editor.editor_menu.menu.unpost()


def test_read_only_caption_context_prevents_mutation_and_opens_editor(app: Application) -> None:
	"""Verify read only caption context prevents mutation and opens editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption])[Body]')
	block=app.editor.figure_widgets[0]
	menu=popup(app,block.upper.editor)
	assert menu.entrycget('Cut','state')=='disabled' and menu.entrycget('Paste','state')=='disabled'
	assert 'Edit enclosing block' in labels(menu)
	menu.invoke('Edit enclosing block');assert app.draft is not None
	app.cancel_equation()
