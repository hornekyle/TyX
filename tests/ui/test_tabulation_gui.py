"""Check realized tab positions against spaces, wrapping, raw fonts and zoom."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import tkinter as tk


import pytest
from tkinter import font
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.editor.indentation import indent_widget
from tyx.ui.editor.tabulation import tab_metrics


def pixels(widget: tk.Widget,display_font: Any | None=None) -> Any:
	"""Return the pixels for the tabulation GUI.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	display_font : object | None, optional
		Test case display font supplied to this regression check.

	Returns
	-------
	object
		The pixels for the tabulation GUI.
	"""
	f=font.Font(root=widget,font=display_font or widget.cget('font'))
	size=f.actual('size')
	em=-size if size<0 else widget.winfo_fpixels(f'{size}p')
	return max(1,round(em*widget._root().preferences.tab_width))


def assert_stop(widget: tk.Widget) -> None:
	"""Return the assert stop for the tabulation GUI.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	"""
	actual=widget.tk.splitlist(widget.cget('tabs'))
	assert float(str(actual[0]))==pixels(widget)
	assert str(widget.cget('tabstyle'))=='wordprocessor'
	for tag in ('typst_command','raw_inline','raw_block','heading','list_marker','definition_term'):
		if tag in widget.tag_names() and widget.tag_cget(tag,'font'):
			stops=widget.tk.splitlist(widget.tag_cget(tag,'tabs'))
			assert float(str(stops[0]))==pixels(widget,widget.tag_cget(tag,'font'))


@pytest.mark.parametrize('width',[1,2,2.5,8])
def test_tabs_follow_em_not_space_width(app: Application,width: int) -> None:
	"""Verify tabs follow em not space width.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	width : int
		Available or requested horizontal extent.
	"""
	app.deiconify()
	dialog=app.show_preferences();dialog.tab_width.set(str(width));assert dialog.apply(True)
	set_document(app,'\tBody\n')
	app.update();assert_stop(app.editor)
	assert app.editor.bbox('1.1')[0]-app.editor.bbox('1.0')[0]==pixels(app.editor)
	original=pixels(app.editor)
	# Same point size, different family: em remains the same.
	dialog=app.show_preferences('Fonts');dialog.font_vars['body']['family'].set('mono');assert dialog.apply(True)
	app.update();assert_stop(app.editor)
	assert pixels(app.editor)==original
	assert app.editor.bbox('1.1')[0]-app.editor.bbox('1.0')[0]==original
	app.set_zoom(200);app.update();assert_stop(app.editor)
	assert abs(pixels(app.editor)-original*2)<=1


def test_wrapped_lists_and_definition_margins_use_configured_width(app: Application) -> None:
	"""Verify wrapped lists and definition margins use configured width.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	dialog=app.show_preferences();dialog.tab_width.set('6');assert dialog.apply(True)
	source='\t- '+('long words '*45)+'\n\t/ Term: '+('definition '*40)+'\n'
	set_document(app,source)
	for item in app.document.index.list_items:
		margin=app.editor.tag_cget(f'list_wrap_{item.line_start}','lmargin2')
		assert float(margin)==2*pixels(app.editor)


def test_existing_nested_fields_raw_and_commands_update_with_zoom(app: Application) -> None:
	"""Verify existing nested fields raw and commands update with zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.spell_enabled.set(False)
	source='#figure(caption:[\tCaption])[\n\t```text\n\tRaw\n\t```\n#ref(<fig>)\n] <fig>\n'
	set_document(app,source);block=app.editor.figure_widgets[0]
	dialog=app.show_preferences();dialog.tab_width.set('8');assert dialog.apply(True)
	assert app.document.text==source and app.editor.figure_widgets[0] is block
	assert_stop(block.lower.editor)
	app.open_component(app.document.index.figures[0].span)
	for session in app.draft.sessions:assert_stop(session.editor)
	assert_stop(app.draft.arguments_text)
	app.set_zoom(200)
	for session in app.draft.sessions:assert_stop(session.editor)
	assert_stop(app.draft.arguments_text)
	body=app.draft.body.editor
	width,space=tab_metrics(body)
	import math
	count=math.ceil(width/space)
	body.insert('end-1c','\n'+' '*count+'word')
	body.tag_add('sel',body.index('end-1c linestart'),'end-1c')
	indent_widget(body,True)
	assert body.app.document.text.endswith('\nword')
	app.undo();assert body.app.document.text.endswith('\n'+' '*count+'word')


def test_inserted_table_uses_one_tab_unit(app: Application) -> None:
	"""Verify inserted table uses one tab unit.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.preferences.save(tab_width=8)
	app.apply_editor_indentation()
	menu=app.menu_widget
	insert=app.nametowidget(menu.entrycget(menu.index('Insert'),'menu'))
	insert.invoke('Table')
	assert '\n\t#table(' in app.document.text


@pytest.mark.parametrize('identifier',['-', '+', '123.', '/ A much longer definition term:'])
@pytest.mark.parametrize('prefix',['', '  ', '\t'])
def test_list_separator_and_real_wrapped_line_positions(app: Application,identifier: str,prefix: str) -> None:
	"""Verify list separator and real wrapped line positions.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	identifier : str
		Test case identifier supplied to this regression check.
	prefix : str
		Leading content or identifier prefix retained by the operation.
	"""
	app.deiconify()
	app.geometry('1100x900')
	app.preferences.save(tab_width=2.5)
	app.apply_editor_indentation()
	source=prefix+identifier+' '+('word '*100)+'\n'
	set_document(app,source)
	editor=app.editor
	item=app.document.index.list_items[0]
	interval,space=tab_metrics(editor)
	from tyx.settings.tabs import indent_columns
	indent=indent_columns(prefix,interval,space)
	separator=len(prefix)+len(identifier)
	body=separator+1
	assert editor.image_cget(editor.widget_index(separator),'image')
	marker_font=app.active_tab.fonts['strong' if identifier in ('-','+') else 'text']
	if item.term:
		expected=indent+interval
	else:
		expected=(int((indent+marker_font.measure(identifier))//interval)+1)*interval
	margin=float(editor.tag_cget('list_wrap_0','lmargin2'))
	assert margin==expected
	origin=editor.bbox('1.0')[0]
	body_box=editor.bbox(editor.widget_index(body))
	assert body_box is not None
	assert (body_box[0]-origin)%interval==0
	if not item.term:
		assert body_box[0]-origin==expected
	wrapped=editor.index(f'{editor.widget_index(body)} display lineend +1c')
	assert editor.bbox(wrapped)[0]-origin==expected
	assert app.document.text==source
	for offset in range(len(prefix+identifier)+3):
		assert editor.source_offset(editor.widget_index(offset))==offset
	editor.select_all();editor.copy()
	assert app.clipboard_get()==source
	app.source_mode.set(True);app.toggle_source();app.update()
	assert editor.get('1.0','end-1c')==source
	app.source_mode.set(False);app.toggle_source();app.update()
	assert editor.image_cget(editor.widget_index(separator),'image')


def test_list_spacing_survives_plain_edits_structural_edits_and_zoom(app: Application) -> None:
	"""Verify list spacing survives plain edits structural edits and zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='Opening prose\n- Body words\n/ Term: Definition\n'
	set_document(app,source)
	app.editor.insert('1.0','More ')
	app.editor.insert('2.end',' extended')
	app.editor.insert('1.0','New line\n')
	app.undo();app.redo()
	app.set_zoom(170);app.update()
	assert app.document.text=='New line\nMore Opening prose\n- Body words extended\n/ Term: Definition\n'
	assert app.editor.get('3.0','3.end')=='- Body words extended'
	assert app.editor.get('4.0','4.end')=='/ Term: Definition'
	for item in app.document.index.list_items:
		margin=float(app.editor.tag_cget(f'list_wrap_{item.line_start}','lmargin2'))
		assert margin==tab_metrics(app.editor)[0]


@pytest.mark.parametrize('identifier',['-', '+', '/ Term:'])
def test_continuation_lines_and_extra_separator_spaces(app: Application,identifier: str) -> None:
	"""Verify continuation lines and extra separator spaces.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	identifier : str
		Test case identifier supplied to this regression check.
	"""
	app.deiconify()
	source='  '+identifier+'  Body 😀\n    Continued text\n'
	set_document(app,source)
	editor=app.editor
	interval,space=tab_metrics(editor)
	item=app.document.index.list_items[0]
	separator=len('  '+identifier)
	assert editor.get(editor.widget_index(separator),editor.widget_index(separator+2))=='  '
	assert editor.image_cget(editor.widget_index(separator),'image')
	second=source.index('    Continued')
	expected=4*space+interval if item.term else max(4*space,interval)
	assert float(editor.tag_cget(f'list_wrap_{second}','lmargin2'))==expected
	for offset in range(len(source)+1):
		assert editor.source_offset(editor.widget_index(offset))==offset
	editor.delete(editor.widget_index(separator),editor.widget_index(separator+1))
	assert app.document.text==source[:separator]+source[separator+1:]
	app.undo();assert app.document.text==source
	assert editor.get('1.0','end-1c')==source


def test_existing_separator_tabs_keep_source_and_exact_stop(app: Application) -> None:
	"""Verify existing separator tabs keep source and exact stop.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='-\tBody\n/ Term:\tDefinition\n'
	set_document(app,source)
	assert app.editor.get('1.0','end-1c')==source
	assert app.editor.tk.call(app.editor._w,'get','-displaychars','1.0','end-1c')==source
	for item in app.document.index.list_items:
		separator=item.term.end+1 if item.term else item.marker.end
		assert app.editor.image_cget(app.editor.widget_index(separator),'image')
	app.editor.select_all();app.editor.copy()
	assert app.clipboard_get()==source
