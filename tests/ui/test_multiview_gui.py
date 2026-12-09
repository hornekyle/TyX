"""Verify split views share source while retaining independent state.

Split panes share source and identity while retaining independent view
state.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark


@pytest.mark.parametrize('orient',['horizontal','vertical'])
def test_split_synchronizes_typing_undo_and_identity(app: Application,orient: Any) -> None:
	"""Verify split synchronizes typing undo and identity.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	orient : object
		Test case orient supplied to this regression check.
	"""
	app.deiconify();set_document(app,'Before $x$ after\n'+'Line\n'*60)
	first=app.active_view;owner=app.active_tab
	app.workspace.split(orient);app.update();second=app.active_view
	assert second is not first and second.document is first.document
	assert len(app.tabs)==1 and len(list(app.workspace.leaves()))==2
	assert str(first.identity_control.cget('image'))==str(second.identity_control.cget('image'))
	assert first.view_frame.cget('highlightbackground')==owner.identity_color==second.view_frame.cget('highlightbackground')
	assert str(app.notebook.tab(owner.frame,'image'))==str(owner.identity_photo)
	first.editor.mark_set('insert','1.3');second.editor.insert('1.2','new');app.update()
	assert first.document.text==second.document.text and 'new' in first.editor.get('1.0','1.end')
	assert first.editor.source_offset('insert')==6
	app.undo();assert app.document.text.startswith('Before')
	app.redo();assert app.document.text.startswith('Benewfore')
	app.workspace.swap(second);app.update()
	assert [leaf.view for leaf in app.workspace.leaves()]==[second,first]
	app.workspace.close_view(second);app.update()
	assert len(list(app.workspace.leaves()))==1 and app.tabs==[owner]
	assert len(owner.views)==1 and owner.views[0] is first


def test_tabs_assign_documents_to_focused_pane_and_nested_splits_close(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify tabs assign documents to focused pane and nested splits close.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui import app as module
	monkeypatch.setattr(module.messagebox,"askyesnocancel",lambda *a,**k:False)
	app.deiconify();a=app.active_tab;set_document(app,'First')
	app.workspace.split('horizontal');right=app.active_view
	path=tmp_path/'other.typ';path.write_text('Second');b=app.open_path(path);app.update()
	leaves=list(app.workspace.leaves());assert [leaf.view.owner_doc for leaf in leaves]==[a,b]
	assert a.identity_photo is not b.identity_photo
	app.workspace.focus(leaves[0].view);app.activate_tab(b);app.update()
	assert [leaf.view.owner_doc for leaf in app.workspace.leaves()]==[b,b]
	app.editor.insert('end-1c',' edit');app.update()
	assert all(leaf.view.document.text=='Second edit' for leaf in app.workspace.leaves())
	app.workspace.split('vertical');app.update()
	assert len(list(app.workspace.leaves()))==3
	app.close_tab();app.update()
	assert app.tabs==[a] and len(list(app.workspace.leaves()))==1
	assert app.document.text=='First'


def test_inline_draft_protection_and_source_mode_are_per_view(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify inline draft protection and source mode are per view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();set_document(app,'Before $x$ after')
	first=app.active_view;app.workspace.split('horizontal');second=app.active_view
	second.source_mode.set(True);second.toggle_source();app.update()
	assert not first.source_mode.get() and second.source_mode.get()
	app.workspace.focus(first);app.open_equation(app.document.index.equations[0]);draft=app.draft
	app.workspace.focus(second);before=app.document.text;second.editor.insert('1.0','blocked')
	assert app.document.text==before and first.draft is draft
	app.undo();assert app.document.text==before and first.draft is draft
	app.workspace.focus(first);app.cancel_equation();app.workspace.focus(second)
	second.editor.insert('1.0','allowed ');app.update();assert app.document.text.startswith('allowed ')


def test_shared_equation_images_survive_typing_swap_close_and_zoom(app: Application) -> None:
	"""Verify shared equation images survive typing swap close and zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Before $x^2$ after\n')
	first=app.active_view;app.workspace.split('horizontal');second=app.active_view
	wait_for(app,lambda: all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	widgets=[view.editor.equation_widgets[0] for view in (first,second)]
	images=[str(view.preview_bindings[0].widget.cget('image')) for view in (first,second)]
	second.editor.insert('1.3','new');app.update()
	assert [view.editor.equation_widgets[0] for view in (first,second)]==widgets
	assert [str(view.preview_bindings[0].widget.cget('image')) for view in (first,second)]==images
	app.set_zoom(150)
	wait_for(app,lambda: all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	assert first.zoom==second.zoom==150 and all(view.editor.equation_widgets[0] is widget for view,widget in zip((first,second),widgets))
	app.workspace.close_view(second);app.update()
	assert first.preview_bindings[0].widget._equation_photo is not None


def test_external_reload_updates_all_views_and_independent_source_modes(app: Application,tmp_path: Path) -> None:
	"""Verify external reload updates all views and independent source modes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'file.typ';path.write_text('Before $x$ after');app.open_path(path);app.deiconify()
	owner=app.active_tab;first=app.active_view;app.workspace.split('horizontal');second=app.active_view
	second.source_mode.set(True);second.toggle_source()
	first.editor.mark_set('insert',first.editor.widget_index(3));second.editor.mark_set('insert','1.4')
	path.write_text('External $y$ after');app.external_files.check_now()
	wait_for(app,lambda:owner.external_change is not None)
	assert first.external_banner.winfo_ismapped() and second.external_banner.winfo_ismapped()
	app.reload_disk(owner);wait_for(app,lambda: app.document.text.startswith('External'))
	assert first.document is second.document and second.editor.get('1.0','end-1c')=='External $y$ after'
	assert first.editor.source_offset('insert')==3 and second.editor.source_offset('insert')==4
	assert first.editor.equation_widgets and not second.editor.equation_widgets
	assert not first.external_banner.winfo_ismapped() and not second.external_banner.winfo_ismapped()


def test_closing_primary_pane_keeps_editable_document_and_root_tab(app: Application) -> None:
	"""Verify closing primary pane keeps editable document and root tab.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Shared')
	first=app.active_view;owner=app.active_tab;app.workspace.split('horizontal');second=app.active_view
	app.workspace.close_view(first);app.update()
	assert app.active_view is second and app.active_tab is owner and app.tabs==[owner]
	second.editor.insert('end-1c',' text');app.update();assert owner.document.text=='Shared text'
	app.workspace.split('vertical');app.update()
	assert len(list(app.workspace.leaves()))==2
	assert sum(1 for widget in app.workspace.winfo_children() if widget.winfo_class()=='TNotebook')==0


def test_nested_pair_swap_moves_subtree_and_preserves_buffers(app: Application) -> None:
	"""Verify nested pair swap moves subtree and preserves buffers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Buffer')
	app.workspace.split('horizontal');app.workspace.split('vertical');app.update()
	before=list(app.workspace.leaves());left=before[0].view
	app.workspace.swap(left);app.update()
	assert [leaf.view for leaf in app.workspace.leaves()]==[before[1].view,before[2].view,left]
	assert all(leaf.view.document.text=='Buffer' for leaf in app.workspace.leaves())


def test_click_and_ctrl_wheel_target_correct_document(app: Application,tmp_path: Path) -> None:
	"""Verify click and ctrl wheel target correct document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from types import SimpleNamespace
	from tyx.ui.editor.scrolling import route_wheel
	app.deiconify();set_document(app,'First');a=app.active_tab
	app.workspace.split('horizontal');path=tmp_path/'b.typ';path.write_text('Second');b=app.open_path(path);app.update()
	left,right=[leaf.view for leaf in app.workspace.leaves()]
	left.editor.event_generate('<ButtonPress-1>',x=15,y=10);left.editor.event_generate('<ButtonRelease-1>',x=15,y=10);app.update()
	assert app.active_tab is a and app.active_view is left
	route_wheel(SimpleNamespace(widget=right.editor,state=4,num=4),app,-3)
	wait_for(app,lambda:b.zoom==110)
	assert a.zoom==100 and app.active_tab is b


def test_save_all_preserves_visible_views_and_positions(app: Application,tmp_path: Path) -> None:
	"""Verify save all preserves visible views and positions.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	a=tmp_path/'a.typ';a.write_text('One\n'*100);app.open_path(a);app.deiconify()
	app.workspace.split('horizontal');app.update();second=app.active_view
	second.editor.mark_set('insert','40.1');second.editor.yview('40.0');app.update()
	b=tmp_path/'b.typ';b.write_text('Two');app.open_path(b);app.editor.insert('end-1c',' dirty')
	app.activate_tab(app.tabs[0]);app.update();second=app.active_view
	second.editor.mark_set('insert','30.1');second.editor.yview('30.0');app.update()
	second.editor.insert('insert','changed');app.update()
	leaves=[leaf.view for leaf in app.workspace.leaves()];cursor=second.editor.index('insert');scroll=second.editor.yview()
	assert app.save_all();app.update()
	assert [leaf.view for leaf in app.workspace.leaves()]==leaves
	assert app.active_view is second and second.editor.index('insert')==cursor and second.editor.yview()==scroll
	assert b.read_text()=='Two dirty'


def test_switching_views_breaks_shared_typing_undo_group(app: Application) -> None:
	"""Verify switching views breaks shared typing undo group.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Start')
	first=app.active_view;app.workspace.split('horizontal');second=app.active_view
	second.editor.insert('end-1c',' second')
	app.workspace.focus(first);first.editor.insert('1.0','first ')
	app.undo();assert app.document.text=='Start second'
	app.undo();assert app.document.text=='Start'


@pytest.mark.parametrize('orient,nested',[('horizontal','horizontal'),('vertical','vertical'),('horizontal','vertical'),('vertical','horizontal')])
def test_splitting_keeps_existing_sash_sizes(app: Application,orient: str,nested: str) -> None:
	"""Verify splitting keeps existing sash sizes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	orient : str
		Test case orient supplied to this regression check.
	nested : str
		Test case nested supplied to this regression check.
	"""
	app.deiconify();app.geometry('1200x900');app.update()
	workspace=app.workspace;workspace.split(orient);app.update();root=workspace.tree
	size=root.paned.winfo_width() if orient=='horizontal' else root.paned.winfo_height()
	root.paned.sashpos(0,round(size*.3));app.update();position=root.paned.sashpos(0)
	workspace.split(nested);app.update()
	assert abs(root.paned.sashpos(0)-position)<=2
	branch=root.second;size=branch.paned.winfo_width() if nested=='horizontal' else branch.paned.winfo_height()
	branch.paned.sashpos(0,round(size*.65));app.update();inner=branch.paned.sashpos(0)
	workspace.split(nested);app.update()
	assert abs(root.paned.sashpos(0)-position)<=2
	assert abs(branch.paned.sashpos(0)-inner)<=2
	workspace.close_view(app.active_view);app.update()
	assert abs(root.paned.sashpos(0)-position)<=2
	assert abs(branch.paned.sashpos(0)-inner)<=2


def test_quick_repeated_splits_keep_sizes_pending_geometry(app: Application) -> None:
	"""Verify quick repeated splits keep sizes pending geometry.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.geometry('1200x900');app.update()
	workspace=app.workspace;workspace.split('horizontal');app.update();root=workspace.tree
	root.paned.sashpos(0,round(root.paned.winfo_width()*.04));app.update()
	position=root.paned.sashpos(0)
	workspace.split('vertical')
	workspace.split('horizontal')
	app.update()
	assert abs(root.paned.sashpos(0)-position)<=2
	assert not workspace._restore_nodes and workspace.layout_timer is None
	workspace.swap(app.active_view);app.update()
	assert abs(root.paned.sashpos(0)-position)<=2


def test_splits_restore_when_hidden_workspace_becomes_visible(app: Application) -> None:
	"""Verify splits restore when hidden workspace becomes visible.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	workspace=app.workspace
	workspace.split('horizontal');workspace.split('vertical')
	app.deiconify();app.geometry('1200x900');app.update()
	root=workspace.tree
	assert abs(root.paned.sashpos(0)/root.paned.winfo_width()-.5)<.01
	assert abs(root.second.paned.sashpos(0)/root.second.paned.winfo_height()-.5)<.01
	assert not workspace._restore_nodes and workspace.layout_timer is None


def test_only_active_toolbar_uses_light_document_color_across_themes(app: Application,tmp_path: Path) -> None:
	"""Verify only active toolbar uses light document color across themes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tyx.settings.color_sequence import color_variants
	app.deiconify();first=app.active_view
	app.workspace.split('horizontal');app.update()
	path=tmp_path/'other.md';path.write_text('# Another document\n')
	second=app.open_path(path);app.update()
	assert first.identity_color!=second.identity_color
	backgrounds=[view.editor.cget('background') for view in (first,second)]
	for theme in ('clam','BeOS','Irixium'):
		app.style.theme_use(theme);app.update()
		for active,inactive in ((first,second),(second,first)):
			app.workspace.focus(active);app.update();app.theme_surfaces.refresh()
			light=color_variants(active.identity_color)[1]
			for widget in (active.view_header,active.type_controls,active.source_toggle,active.identity_control,active.split_horizontal_control):
				assert app.style.lookup(widget.cget('style'),'background')==light
			assert active.control_slot.canvas.cget('background')==light
			assert inactive.view_header.cget('style')==''
			assert inactive.source_toggle.cget('style')==''
			assert inactive.control_slot.canvas.cget('background')==app.style.lookup('TFrame','background')
	assert [view.editor.cget('background') for view in (first,second)]==backgrounds
	assert app.theme_surfaces.timer is None
