"""Tabbed workspace, docks, zoom, includes and consolidated preferences."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


import os
import sys
import shlex
import time
from types import SimpleNamespace
import pytest

from tests.ui.test_gui import app, wait_for, set_document
from tyx.core.document import Document
from tyx.ui.editor.scrolling import route_wheel

pytestmark = pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def test_tabs_preserve_drafts_undo_zoom_and_existing_buffers(app: Application,tmp_path: Path) -> None:
	"""Verify tabs preserve drafts undo zoom and existing buffers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	first = app.active_tab
	set_document(app,'First $ x $')
	wait_for(app,lambda: all(card.populated for card in app.preview_bindings))
	app.open_equation(app.document.index.equations[0])
	app.draft.code.insert('end-1c',' ')
	draft = app.draft
	app.set_zoom(125)
	app.new()
	second = app.active_tab
	app.editor.insert('1.0','Second')
	app.undo(); assert app.document.text==''
	app.redo(); assert app.document.text=='Second'
	app.activate_tab(first)
	assert app.draft is draft and app.active_tab.zoom==130
	assert app.document.text=='First $ x $'
	app.activate_tab(second)
	assert app.document.text=='Second' and app.active_tab.zoom==100
	path = tmp_path/'third.typ';path.write_text('Third')
	tab = app.open_path(path);tab.editor.insert('end-1c',' unsaved')
	assert app.open_path(path) is tab
	assert tab.document.text=='Third unsaved'
	assert len(app.tabs)==3


def test_panels_move_all_edges_float_and_preserve_tree_state(app: Application) -> None:
	"""Verify panels move all edges float and preserve tree state.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app,'= Main <main>\n== Child\n$x$ <eq>\nSee @eq')
	panel = app.dock_host.panels['references']
	row = next(row for row,target in panel.targets.items() if target.label.name=='eq')
	panel.tree.item(row,open=False);panel.tree.selection_set(row)
	for edge in ('right','top','bottom','floating','left','hidden','right'):
		panel.dock(edge)
		app.update()
		assert panel.position==edge
		assert panel.tree.selection()==(row,) and not panel.tree.item(row,'open')
		assert panel.floating==(edge=='floating')
	app.editor.insert('end-1c','\n= Last')
	assert panel.tree.selection()==(row,) and not panel.tree.item(row,'open')
	outline = app.dock_host.panels['outline']
	assert [outline.tree.item(row,'text') for row in outline.targets]==['Main','Child','Last']


def test_include_trees_cross_file_jumps_and_unsaved_index(app: Application,tmp_path: Path) -> None:
	"""Verify include trees cross file jumps and unsaved index.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	main = tmp_path/'main.typ'; child=tmp_path/'child.typ'
	main.write_text('= Main <main>\n#include "child.typ"\nSee @child')
	child.write_text('= Included <child>\nSee @main')
	main_tab = app.open_path(main)
	wait_for(app,app.references_available)
	assert [doc.path for doc in app.project_documents]==[main,child]
	refs = app.dock_host.panels['references']
	assert len(refs.tree.get_children())==2
	row = next(row for row,target in refs.targets.items() if target.label.name=='child')
	refs.tree.selection_set(row);refs.go()
	wait_for(app,lambda: app.document.path==child and app.references_available())
	assert len(app.tabs)==2
	assert app.editor.source_offset('insert')==0
	app.editor.insert('end-1c','\n== Added unsaved')
	app.activate_tab(main_tab)
	outline = app.dock_host.panels['outline']
	assert any(outline.tree.item(row,'text')=='Added unsaved' for row in outline.targets)
	# A child occurrence of a label in the main file opens its owning file.
	row = next(row for row,target in refs.targets.items() if target.label.name=='main')
	refrow = refs.tree.get_children(row)[0]
	refs.tree.selection_set(refrow);refs.go()
	wait_for(app,lambda: app.document.path==child and app.references_available())
	assert app.editor.selection() is not None


def test_zoom_renders_equations_at_target_size_without_source_edits(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify zoom renders equations at target size without source edits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify()
	set_document(app,'= Heading\n#figure(caption:[Caption $ x $])[Body $y$]\n$ z $')
	wait_for(app,lambda: all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	source = app.document.text
	widgets = list(app.editor._views.values())
	# The main card list now includes figure bodies as well as equations.
	label = app.editor.equation_widgets[0].preview_binding.widget
	before = app.tk.call('image','width',app.tk.splitlist(label.cget('image'))[0])
	requests=[]
	original=app.renderer.request
	def capture(values: Any) -> None:
		"""Capture the result or arguments produced by the tested operation.

		Parameters
		----------
		values : object
			Values supplied for validation, lookup or assignment.
		"""
		values=list(values);requests.extend(values);original(values)
	monkeypatch.setattr(app.renderer,'request',capture)
	app.set_zoom(200)
	wait_for(app,lambda: all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	after = app.tk.call('image','width',app.tk.splitlist(label.cget('image'))[0])
	assert abs(after-before*2)<=2 and requests
	assert all(request.zoom==200 for request in requests)
	assert list(app.editor._views.values())==widgets
	assert app.document.text==source and not app.document.dirty
	app.set_zoom(25);assert app.active_tab.zoom==30
	app.set_zoom(400);assert app.active_tab.zoom==400
	app.set_zoom(100)
	route_wheel(SimpleNamespace(widget=app.editor,state=4,num=4),app,-3)
	wait_for(app,lambda: app.active_tab.zoom==110)
	assert round(app.zoom_value.get())==110 and app.zoom_text.get()=='110%'
	monkeypatch.setattr(app.renderer,'request',original)


def test_preferences_consolidate_theme_build_commands_and_panels(app: Application,tmp_path: Path) -> None:
	"""Verify preferences consolidate theme build commands and panels.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tyx.settings.preferences import Preferences
	dialog=app.show_preferences()
	assert set(dialog.pages)=={'Appearance','Editing','Colors','Fonts','Inline commands','Build','Panels','Spelling','Keyboard shortcuts','Configuration Files'}
	dialog.theme.set(app.detect_themes()[0])
	dialog.toolbar.set('text');dialog.background.set('#eeddcc')
	dialog.zoom.set('140');dialog.command.set('echo {file}');dialog.directory.set('..')
	dialog.commands.insert('end','note\n')
	dialog.positions['outline'].set('bottom')
	assert dialog.apply(True)
	prefs=Preferences()
	assert prefs.theme==app.style.theme_use()
	assert prefs.default_zoom==140 and prefs.build_command=='echo {file}' and prefs.build_directory=='..'
	assert prefs.docks['outline']=='bottom' and prefs.inline_commands==('note',)
	app.new();assert app.active_tab.zoom==140 and app.editor.cget('background')=='#eeddcc'


def test_build_saves_dirty_tabs_and_runs_in_active_document_directory(app: Application,tmp_path: Path) -> None:
	"""Verify build saves dirty tabs and runs in active document directory.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	main=tmp_path/'main.typ';other=tmp_path/'other.typ'
	main.write_text('Main');other.write_text('Other')
	first=app.open_path(main);first.editor.insert('end-1c',' changed')
	second=app.open_path(other);second.editor.insert('end-1c',' changed')
	command=shlex.quote(sys.executable)+' -c '+shlex.quote('from pathlib import Path; print(Path.cwd()); Path("built.txt").write_text("done")')
	app.preferences.save(build_command=command,build_directory='.')
	app.build_document()
	assert app.builder.future is not None
	wait_for(app,lambda: app.builder.future is None)
	assert (tmp_path/'built.txt').read_text()=='done'
	assert main.read_text()=='Main changed' and other.read_text()=='Other changed'
	assert app.active_tab is second and app.status.get()=='Build succeeded.'
	assert str(tmp_path) in app.build_output
	assert app.build_panel.position=='bottom'
	assert app.build_panel.text.get('1.0','end-1c')==app.build_output
	assert not hasattr(app,'export_pdf')
	assert not hasattr(app,'build_window')


def test_build_output_dock_moves_and_retains_log_and_preferences(app: Application) -> None:
	"""Verify build output dock moves and retains log and preferences.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.settings.preferences import Preferences
	app.deiconify()
	panel = app.build_panel
	assert panel.position=='hidden'
	app.build_output = 'A build log\nProcess exited with status 0.\n'
	app.show_build_output()
	widget = panel.text
	assert panel.position=='bottom'
	for edge in ('left','top','right','floating','bottom','hidden'):
		panel.dock(edge)
		app.update()
		app.build_output += 'More output\n'
		app.update_build_output()
		assert panel.text is widget
		assert widget.get('1.0','end-1c')==app.build_output
		assert widget.cget('state')=='disabled'
		assert Preferences().docks['build_output']==edge
	app.show_build_output()
	assert panel.position=='bottom'
	panel.dock('top')
	app.show_build_output()
	assert panel.position=='top'
	# Navigation refresh and loading guards only operate on navigation panels.
	app.editor.insert('1.0','= Heading <h>')
	app.update_reference_access()
	assert widget.get('1.0','end-1c')==app.build_output
	dialog = app.show_preferences('Panels')
	assert dialog.positions['build_output'].get()=='top'
	dialog.positions['build_output'].set('left')
	assert dialog.apply(True)
	assert panel.position=='left'


def test_custom_directory_dialog_selects_current_and_child(app: Application,tmp_path: Path) -> None:
	"""Verify custom directory dialog selects current and child.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tyx.ui.dialogs.files import FileDialog
	child=tmp_path/'child';child.mkdir()
	dialog=FileDialog(app,directory=True,initialdir=tmp_path)
	wait_for(app,lambda: not dialog.busy)
	dialog.accept()
	assert dialog.result==str(tmp_path)
	dialog=FileDialog(app,directory=True,initialdir=tmp_path)
	wait_for(app,lambda: not dialog.busy)
	row=next(row for row,entry in dialog.entries.items() if entry.path==child)
	dialog.tree.selection_set(row);dialog.accept()
	assert dialog.result==str(child)


def test_cross_file_rename_keeps_code_label_reference_syntax(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify cross file rename keeps code label reference syntax.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	main=tmp_path/'main.typ';child=tmp_path/'child.typ'
	main.write_text('= Main <old>\n#include "child.typ"')
	child.write_text('See @old and #ref(<old>)')
	app.open_path(main)
	wait_for(app,app.references_available)
	panel=app.dock_host.panels['references']
	row=next(row for row,target in panel.targets.items() if target.label.name=='old')
	panel.tree.selection_set(row)
	monkeypatch.setattr('tyx.ui.dialogs.prompts.simpledialog.askstring',lambda *a,**k:'new')
	app.label_selected()
	assert app.document.path==main and '<new>' in app.document.text
	tab=next(tab for tab in app.tabs if tab.document.path==child)
	assert tab.document.text=='See @new and #ref(<new>)'
	assert tab.document.dirty and child.read_text()=='See @old and #ref(<old>)'
	assert app.save_all()
	assert child.read_text()=='See @new and #ref(<new>)'


def test_close_tab_cancel_and_discard_keep_other_documents(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify close tab cancel and discard keep other documents.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	first=app.active_tab;app.editor.insert('1.0','First')
	app.new();second=app.active_tab;app.editor.insert('1.0','Second')
	monkeypatch.setattr('tyx.ui.app.messagebox.askyesnocancel',lambda *a,**k:None)
	app.close_tab()
	assert app.active_tab is second and len(app.tabs)==2
	monkeypatch.setattr('tyx.ui.app.messagebox.askyesnocancel',lambda *a,**k:False)
	app.close_tab()
	assert app.active_tab is first and first.document.text=='First'
	app.close_tab()
	assert len(app.tabs)==1 and app.document.text==''


def test_inactive_tab_render_uses_its_fonts_and_document_root(app: Application,tmp_path: Path) -> None:
	"""Verify inactive tab render uses its fonts and document root.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	firstpath=tmp_path/'one'/'main.typ';firstpath.parent.mkdir()
	firstpath.write_text('$ x $')
	secondpath=tmp_path/'two.typ';secondpath.write_text('$ y $')
	first=app.open_path(firstpath);app.open_equation(app.document.index.equations[0])
	draft=app.draft
	second=app.open_path(secondpath)
	wait_for(app,lambda: draft.result is not None)
	assert draft.app is first and first.root_path==str(firstpath.parent)
	assert draft.preview_request.root==str(firstpath.parent)
	app.set_zoom(175)
	assert first.zoom==100 and second.zoom==180
	app.activate_tab(first)
	assert app.draft is draft
	assert draft.code.cget('font')==str(first.fonts['code'])


def test_figure_other_arguments_apply_cancel_and_local_undo(app: Application) -> None:
	"""Verify figure other arguments apply cancel and local undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='#figure(placement: top, caption: [Caption $x$], kind: image)[Body] <f>'
	set_document(app,source)
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	assert 'caption:' not in draft.arguments_text.get('1.0','end-1c')
	assert 'placement: top' in draft.arguments_text.get('1.0','end-1c')
	assert draft.caption.document.text=='Caption $x$'
	assert len(draft.caption.preview_bindings)==1
	draft.arguments_text.delete('1.0','end');draft.arguments_text.insert('1.0','placement: bottom, kind: image')
	draft.arguments_text.edit_separator();draft.arguments_text.focus_force();app.update()
	draft.arguments_text.insert('end-1c',', gap: 4pt');draft.arguments_text.edit_separator()
	app.undo();assert 'gap:' not in draft.arguments_text.get('1.0','end-1c')
	app.redo();assert 'gap: 4pt' in draft.arguments_text.get('1.0','end-1c')
	app.configure_editor_background('#eeddcc')
	assert draft.arguments_text.cget('background')=='#eeddcc'
	app.set_zoom(125)
	assert draft.arguments_text.cget('font')==str(app.active_tab.fonts['code'])
	draft.apply()
	assert app.draft is None and 'placement: bottom' in app.document.text and 'caption: [Caption $x$]' in app.document.text
	app.undo();assert app.document.text==source
	app.open_component(app.document.index.figures[0].span)
	app.draft.arguments_text.delete('1.0','end');app.draft.apply()
	assert app.document.index.figures[0].arguments_value.strip()==''
	app.undo();assert app.document.text==source
	app.open_component(app.document.index.figures[0].span)
	app.draft.arguments_text.insert('end-1c',', gap: 8pt');app.draft.cancel()
	assert app.document.text==source


def test_figure_argument_reference_navigation_and_nested_edits(app: Application) -> None:
	"""Verify figure argument reference navigation and nested edits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='#figure(supplement: [See @eq], caption: [Caption], kind: <eq>)[Body $x$ <eq>] <fig>'
	set_document(app,source)
	first,last=app.document.index.references
	for reference in (first,last):
		app.navigate_source(reference.start,reference.end)
		app.update()
		widget=app.draft.arguments_text
		assert widget.get('sel.first','sel.last')==source[reference.start:reference.end]
		app.cancel_equation()
	app.open_component(app.document.index.figures[0].span)
	app.draft.caption.editor.insert('end-1c',' #figure(placement: top, caption:[Inner])[Nested]')
	assert len(app.draft.caption.editor.figure_widgets)==1
	app.draft.apply()
	assert len(app.document.index.figures)==2


def test_list_decoration_source_mapping_clipboard_edit_and_undo(app: Application) -> None:
	"""Verify list decoration source mapping clipboard edit and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='- First\n- Second\n\n+ One\n  + Inner\n+ Two\n\n/ Term: Description\n5. Explicit number'
	set_document(app,source)
	assert app.editor.get('1.0','end-1c')==source
	assert not app.editor._views
	marked=app.editor.tag_ranges('list_marker')
	assert [app.editor.get(a,b) for a,b in zip(marked[::2],marked[1::2])]==['-','-','+','+','+','/']
	term=app.editor.tag_ranges('definition_term')
	assert app.editor.get(*term)=='Term:'
	assert app.editor.tag_cget('list_marker','foreground')=='#2ca02c'
	assert app.editor.tag_cget('definition_term','foreground')=='#2ca02c'
	assert app.active_tab.fonts['strong'].cget('weight')=='bold'
	from tyx.ui.editor.tabulation import tab_metrics
	assert float(app.editor.tag_cget('list_wrap_0','lmargin2'))==tab_metrics(app.editor)[0]
	assert 'definition_term' not in app.editor.tag_names(app.editor.widget_index(source.index('Description')))
	for offset in range(len(source)+1):
		assert app.editor.source_offset(app.editor.widget_index(offset))==offset
	app.editor.select_all();app.editor.copy()
	assert app.clipboard_get()==source
	app.editor.insert('end-1c',' extended')
	app.undo();assert app.document.text==source
	app.source_mode.set(True);app.toggle_source()
	assert app.editor.get('1.0','end-1c')==source
	assert not app.editor.tag_ranges('definition_term')
	app.source_mode.set(False);app.toggle_source()
	app.editor.delete('1.0')
	assert app.document.text==source[1:]
	app.undo();assert app.document.text==source


def test_list_decoration_nested_previews_and_zoom(app: Application) -> None:
	"""Verify list decoration nested previews and zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='#figure(caption:[\n- Caption item\n])[\n/ Term: Body description\n+ One\n+ Two\n]'
	set_document(app,source)
	block=app.editor.figure_widgets[0]
	assert block.upper.editor.tag_ranges('list_marker')
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	body=draft.body.editor
	assert body.get('1.0','end-1c')==draft.body.document.text
	marked=body.tag_ranges('list_marker')
	assert [body.get(a,b) for a,b in zip(marked[::2],marked[1::2])]==['/','+','+']
	assert body.get(*body.tag_ranges('definition_term'))=='Term:'
	font_size=app.active_tab.fonts['strong'].cget('size')
	app.set_zoom(200)
	assert app.active_tab.fonts['strong'].cget('size')>font_size
	app.configure_editor_background('#eeddcc')
	assert body.tag_cget('list_marker','foreground')=='#2ca02c'
	assert app.document.text==source and not app.document.dirty
	draft.cancel()


def test_slider_and_wheel_zoom_use_ten_percent_steps(app: Application) -> None:
	"""Verify slider and wheel zoom use ten percent steps.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from types import SimpleNamespace
	app.queue_zoom('137')
	assert app.zoom_value.get()==140 and app.zoom_text.get()=='140%'
	wait_for(app,lambda: app.active_tab.zoom==140)
	app.adjust_zoom_from_wheel(SimpleNamespace(delta=120))
	wait_for(app,lambda: app.active_tab.zoom==150)
	app.adjust_zoom_from_wheel(SimpleNamespace(delta=-120))
	wait_for(app,lambda: app.active_tab.zoom==140)
	for _ in range(4): app.adjust_zoom_from_wheel(SimpleNamespace(delta=30))
	wait_for(app,lambda: app.active_tab.zoom==150)
	assert float(app.zoom_slider.cget('from'))==30
	assert float(app.zoom_slider.cget('to'))==400


def test_find_panel_checked_matches_escapes_replacement_and_undo(app: Application) -> None:
	"""Verify find panel checked matches escapes replacement and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app,'cat CAT cat\nα\nβ')
	app.show_find();panel=app.find_panel
	panel.query.set('cat');panel.find_all()
	assert len(panel.matches)==3 and all(item.checked for item in panel.matches)
	panel.tree.selection_set('1');panel.toggle_selected()
	panel.replacement.set('dog');panel.replace_all()
	assert app.document.text=='dog CAT dog\nα\nβ'
	app.editor.focus_force();app.undo()
	assert app.document.text=='cat CAT cat\nα\nβ'
	panel.query.set(r'α\nβ');panel.find_escapes.set(True);panel.find_all()
	assert len(panel.matches)==1
	panel.replacement.set(r'γ\tδ');panel.replace_escapes.set(True);panel.replace_all()
	assert app.document.text.endswith('γ\tδ')
	panel.hide();assert panel.position=='hidden'
	app.show_find();assert panel.position=='bottom'
	for edge in ('left','right','top','floating','bottom'):
		panel.dock(edge);app.update();assert panel.position==edge


def test_find_selection_only_stale_results_and_navigation(app: Application) -> None:
	"""Verify find selection only stale results and navigation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app,'cat cat cat')
	app.editor.tag_add('sel',app.editor.widget_index(4),app.editor.widget_index(7))
	app.show_find();panel=app.find_panel;panel.selected_only.set(True)
	panel.query.set('cat');panel.find_all()
	assert [(match.start,match.end) for match in panel.matches]==[(4,7)]
	panel.tree.selection_set('0');panel.go()
	assert app.editor.selection()==(4,7)
	panel.replacement.set('dog');panel.replace_all()
	assert app.document.text=='cat dog cat'
	panel.selected_only.set(False);panel.find_all()
	app.editor.insert('end-1c',' more')
	panel.replace_all()
	assert app.document.text=='cat dog cat more'
	assert 'changed' in panel.message.get()
	panel.find_all();panel.check_all(False);panel.replace_all()
	assert app.document.text=='cat dog cat more'


def test_purple_labels_definition_delimiters_and_wrap_indentation(app: Application) -> None:
	"""Verify purple labels definition delimiters and wrap indentation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source='<label>\n  - '+('long text '*25)+'\n  + Another item\n/ Term: Body\n#ref(<label>)'
	set_document(app,source)
	ranges=app.editor.tag_ranges('typst_label')
	assert [app.editor.get(a,b) for a,b in zip(ranges[::2],ranges[1::2])]==['<label>','<label>']
	assert app.editor.tag_cget('typst_label','foreground')=='#9467bd'
	assert app.editor.get(*app.editor.tag_ranges('definition_term'))=='Term:'
	assert 'list_marker' in app.editor.tag_names(app.editor.widget_index(source.index('/')))
	line_start=source.index('  -')
	from tyx.ui.editor.tabulation import tab_metrics
	interval,_=tab_metrics(app.editor)
	marker_end=app.active_tab.fonts['text'].measure('  ')+app.active_tab.fonts['strong'].measure('-')
	assert float(app.editor.tag_cget(f'list_wrap_{line_start}','lmargin2'))==(marker_end//interval+1)*interval
	assert app.document.text==source


def test_build_panel_displays_live_output_before_completion(app: Application,tmp_path: Path) -> None:
	"""Verify build panel displays live output before completion.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'live.typ';path.write_text('Live build')
	app.open_path(path)
	code='import os,time; from pathlib import Path; os.write(1,"live α".encode()); deadline=time.time()+8\nwhile not Path("continue").exists() and time.time()<deadline: time.sleep(.01)\nprint(" finished",flush=True)'
	app.preferences.save(build_command=shlex.quote(sys.executable)+' -c '+shlex.quote(code),build_directory='.')
	app.build_document()
	wait_for(app,lambda:'live α' in app.build_panel.text.get('1.0','end-1c'))
	assert app.builder.future is not None and not app.builder.future.done()
	(tmp_path/'continue').write_text('go')
	wait_for(app,lambda:app.builder.future is None)
	assert 'live α finished' in app.build_output
	assert app.build_panel.text.get('1.0','end-1c')==app.build_output


def test_find_panel_targets_active_document_and_rejects_stale_tab_matches(app: Application) -> None:
	"""Verify find panel targets active document and rejects stale tab matches.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'first first')
	app.show_find();panel=app.find_panel
	panel.query.set('first');panel.find_all()
	app.new();app.editor.insert('1.0','first first')
	panel.replacement.set('second');panel.replace_all()
	assert app.document.text=='first first'
	assert 'changed' in panel.message.get()


def test_find_shortcut_precedes_native_control_h_delete(app: Application) -> None:
	"""Verify find shortcut precedes native control h delete.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Keep every character')
	app.editor.mark_set('insert','end-1c');app.editor.focus_force();app.update()
	app.editor.event_generate('<Control-h>');app.update()
	assert app.document.text=='Keep every character'
	assert app.find_panel.position=='bottom'
