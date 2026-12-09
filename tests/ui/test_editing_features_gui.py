"""Exercise tab dragging, word movement and completion beyond equations."""
from __future__ import annotations
import os
from pathlib import Path
import tkinter as tk
import pytest
from tyx.ui.app import Application
from tests.ui.test_gui import app, set_document, completion_draft


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def focus(app: Application, editor: tk.Text) -> None:
	"""Focus the editing features GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	editor : tk.Text
		Text editor that owns the source-to-display projection.
	"""
	app.deiconify();app.update();editor.focus_force();app.update()


def tab_point(app: Application, position: int) -> tuple[int,int]:
	"""Return the tab point for the editing features GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	position : int
		Position at which the operation applies.

	Returns
	-------
	tuple[int, int]
		The tab point for the editing features GUI.
	"""
	app.update_idletasks();points=[]
	for x in range(app.notebook.winfo_width()):
		try:
			if app.notebook.index(f'@{x},10')==position:points.append(x)
		except tk.TclError:pass
	assert points
	return points[len(points)//2],10


def test_dragging_tabs_updates_model_and_keeps_document_state(app: Application, tmp_path: Path) -> None:
	"""Verify dragging tabs updates model and keeps document state.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	first=app.active_tab;set_document(app,'Original');app.editor.insert('end-1c',' draft')
	app.new();second=app.active_tab;app.new();third=app.active_tab
	for number,tab in enumerate(app.tabs):tab.document.path=tmp_path/f'file-{number}.typ'
	app.update_tab_titles();app.deiconify();app.update()
	start=tab_point(app,0);end=tab_point(app,2)
	app.notebook.event_generate('<ButtonPress-1>',x=start[0],y=start[1]);app.update()
	app.notebook.event_generate('<B1-Motion>',x=end[0],y=end[1]);app.update()
	app.notebook.event_generate('<ButtonRelease-1>',x=end[0],y=end[1]);app.update()
	assert app.tabs==[second,third,first]
	assert list(app.notebook.tabs())==[str(tab.frame) for tab in app.tabs]
	assert app.active_tab is first and first.document.text=='Original draft' and first.document.dirty
	assert app.workspace_controller.drag_tab is None
	app.undo();assert first.document.text=='Original'
	app.shortcuts.execute('next_tab',app.editor,tk.Event())
	assert app.active_tab is second


def test_small_tab_motion_does_not_reorder_and_close_area_is_not_dragged(app: Application) -> None:
	"""Verify small tab motion does not reorder and close area is not dragged.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.new();app.deiconify();app.update();original=app.tabs[:]
	x,y=tab_point(app,0)
	app.notebook.event_generate('<ButtonPress-1>',x=x,y=y)
	app.notebook.event_generate('<B1-Motion>',x=x+2,y=y)
	app.notebook.event_generate('<ButtonRelease-1>',x=x+2,y=y);app.update()
	assert app.tabs==original
	# The existing close hit area still closes the intended reordered tab.
	x=max(point for point in range(app.notebook.winfo_width()) if _tab_at(app,point,y)==0)-2
	app.notebook.event_generate('<ButtonPress-1>',x=x,y=y);app.update()
	assert original[0] not in app.tabs and app.workspace_controller.drag_tab is None


def _tab_at(app: Application, x: int, y: int) -> int:
	"""Return the tab at for the editing features GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	x : int
		Horizontal position in the coordinate system of the operation.
	y : int
		Vertical position in the coordinate system of the operation.

	Returns
	-------
	int
		The tab at for the editing features GUI.
	"""
	try:return app.notebook.index(f'@{x},{y}')
	except tk.TclError:return -1


@pytest.mark.parametrize('source_mode',[False,True])
def test_control_arrows_move_and_select_words_in_document(app: Application, source_mode: bool) -> None:
	"""Verify control arrows move and select words in document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	source_mode : bool
		Whether to enable source mode for this operation.
	"""
	set_document(app,'alpha.beta_gamma + δέλτα')
	if source_mode:app.source_mode.set(True);app.toggle_source()
	editor=app.editor;focus(app,editor);editor.mark_set('insert','1.0')
	editor.event_generate('<Control-Right>');app.update()
	assert editor.source_offset('insert')==6
	editor.event_generate('<Control-Shift-Right>');app.update()
	assert editor.source_offset('insert')==19 and editor.selection()==(6,19)
	editor.event_generate('<Control-Shift-Left>');app.update()
	assert editor.source_offset('insert')==6 and editor.selection() is None
	editor.event_generate('<Control-Left>');app.update()
	assert editor.source_offset('insert')==0


def test_control_arrows_in_equation_drafts(app: Application) -> None:
	"""Verify control arrows in equation drafts.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	code,_=completion_draft(app,'$alpha.beta$');focus(app,code);code.mark_set('insert','1.1')
	code.event_generate('<Control-Right>');app.update()
	assert code.index('insert')=='1.7'
	code.event_generate('<Control-Shift-Left>');app.update()
	assert code.get('sel.first','sel.last')=='alpha.'
	assert app.document.text=='$alpha.beta$'


def test_word_movement_treats_folded_components_atomically(app: Application) -> None:
	"""Verify word movement treats folded components atomically.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'before $alpha + beta$ after');editor=app.editor;focus(app,editor)
	editor.mark_set('insert',editor.widget_index(7));editor.event_generate('<Control-Right>');app.update()
	assert editor.source_offset('insert')==len('before $alpha + beta$')
	editor.event_generate('<Control-Left>');app.update()
	assert editor.source_offset('insert')==7


@pytest.mark.parametrize('source_mode',[False,True])
def test_latex_completion_in_main_editor_is_one_undo_step(app: Application, source_mode: bool) -> None:
	"""Verify latex completion in main editor is one undo step.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	source_mode : bool
		Whether to enable source mode for this operation.
	"""
	set_document(app,'Text '+r'\alpha')
	if source_mode:app.source_mode.set(True);app.toggle_source()
	editor=app.editor;focus(app,editor);editor.mark_set('insert','end-1c')
	completion=editor.completion;completion.update();assert completion.popup is not None
	editor.event_generate('<KeyPress-Tab>');app.update()
	assert app.document.text=='Text α' and completion.popup is None
	app.undo();assert app.document.text=='Text '+r'\alpha'


def test_latex_completion_in_nested_caption_and_body(app: Application) -> None:
	"""Verify latex completion in nested caption and body.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption \\alpha])[Body \\beta] <fig>')
	app.open_component(app.document.index.figures[0].span);app.update()
	for session,expected in ((app.draft.caption,'Caption α'),(app.draft.body,'Body β')):
		editor=session.editor;focus(app,editor);editor.mark_set('insert','end-1c')
		editor.completion.update();assert editor.completion.popup is not None
		editor.event_generate('<KeyPress-Tab>');app.update()
		assert session.document.text==expected
	assert 'Caption \\alpha' in app.document.text


def test_label_completion_keeps_priority_with_both_completers_installed(app: Application) -> None:
	"""Verify label completion keeps priority with both completers installed.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'= Heading <alpha>\nSee @alp');editor=app.editor;focus(app,editor)
	editor.mark_set('insert','end-1c');app.shortcuts.install(editor)
	editor.label_completion.update();assert editor.label_completion.popup is not None
	editor.event_generate('<KeyPress-Tab>');app.update()
	assert app.document.text.endswith('See @alpha')


def test_latex_completion_opens_while_typing_in_document(app: Application) -> None:
	"""Verify latex completion opens while typing in document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tests.ui.test_gui import type_completion
	set_document(app,'Text ');editor=app.editor;focus(app,editor);editor.mark_set('insert','end-1c')
	type_completion(app,editor,r'\alpha')
	assert editor.completion.popup is not None
	editor.event_generate('<KeyPress-Return>');app.update()
	assert app.document.text=='Text α'


def test_completion_and_word_movement_in_argument_fields(app: Application) -> None:
	"""Verify completion and word movement in argument fields.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption], supplement:[Text])[Body] <fig>')
	app.open_component(app.document.index.figures[0].span);app.update()
	editor=app.draft.arguments_text;focus(app,editor)
	editor.delete('1.0','end');editor.insert('1.0',r'[\alpha]');editor.mark_set('insert','1.7')
	editor.completion.update();assert editor.completion.popup is not None
	editor.event_generate('<KeyPress-Tab>');app.update()
	assert editor.get('1.0','end-1c')=='[α]'
	editor.delete('1.0','end');editor.insert('1.0','first.second');editor.mark_set('insert','1.0')
	editor.event_generate('<Control-Right>');app.update()
	assert editor.index('insert')=='1.6'
	assert 'supplement:[Text]' in app.document.text


def test_dragging_a_tab_preserves_split_views_and_staged_draft(app: Application) -> None:
	"""Verify dragging a tab preserves split views and staged draft.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption])[Body] <f>')
	first=app.active_tab
	app.workspace.split('horizontal');views=first.views[:]
	app.open_component(app.document.index.figures[0].span);draft=app.draft
	draft.body.editor.insert('end-1c',' staged')
	app.new();second=app.active_tab
	app.deiconify();app.update();start=tab_point(app,0);end=tab_point(app,1)
	app.notebook.event_generate('<ButtonPress-1>',x=start[0],y=start[1]);app.update()
	app.notebook.event_generate('<B1-Motion>',x=end[0],y=end[1])
	app.notebook.event_generate('<ButtonRelease-1>',x=end[0],y=end[1]);app.update()
	assert app.tabs==[second,first] and first.views==views
	assert any(view.draft is draft for view in views)
	assert draft.body.document.text=='Body staged'
