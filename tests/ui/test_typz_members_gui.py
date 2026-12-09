"""Archive creation, membership actions and internal tree dragging."""
from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
import pytest
from tests.ui.test_gui import app,wait_for,pytestmark
from tests.services.test_typz import make_archive
from tyx.services.typz import zipfile

if TYPE_CHECKING:
	from tyx.ui.app import Application


def test_create_add_and_delete_through_archive_buttons(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify create add and delete through archive buttons.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'new.typz';app.deiconify();panel=app.dock_host.panels['archive']
	monkeypatch.setattr('tyx.ui.dialogs.files.asksaveasfilename',lambda **kwargs:str(path))
	panel.buttons['New project…'].invoke();wait_for(app,lambda:app.active_tab.session.archive is not None)
	project=app.active_tab.session.archive;assert project.entry=='main.typ' and path.is_file()
	before=path.read_bytes()
	monkeypatch.setattr('tyx.ui.controllers.archive_members.simpledialog.askstring',lambda *args,**kwargs:'assets')
	panel.buttons['New folder…'].invoke();assert project.dirty and 'assets' in project.folders
	monkeypatch.setattr('tyx.ui.controllers.archive_members.simpledialog.askstring',lambda *args,**kwargs:'note.typ')
	panel.buttons['New file…'].invoke();assert app.document.path==project.root/'assets/note.typ'
	app.editor.insert('1.0','Unsaved new file');app.update()
	one=tmp_path/'one.bin';one.write_bytes(b'\x00\x01');two=tmp_path/'two.txt';two.write_text('Second')
	monkeypatch.setattr('tyx.ui.dialogs.files.askopenfilenames',lambda **kwargs:(str(one),str(two)))
	panel.buttons['Add files…'].invoke()
	assert {'assets/one.bin','assets/two.txt','assets/note.typ'}<=project.names
	assert path.read_bytes()==before
	panel.buttons['Save project'].invoke();assert not project.dirty and not app.document.dirty
	with zipfile.ZipFile(path) as archive:assert archive.read('assets/note.typ')==b'Unsaved new file'
	panel.select_member(project,'assets');monkeypatch.setattr('tyx.ui.controllers.archive_members.messagebox.askyesno',lambda *args,**kwargs:True)
	panel.buttons['Delete'].invoke();assert 'assets' not in project.folders and not any(name.startswith('assets/') for name in project.names)
	assert all(tab.document.path!=project.root/'assets/note.typ' for tab in app.tabs)
	with zipfile.ZipFile(path) as archive:assert 'assets/note.typ' in archive.namelist()
	panel.buttons['Save project'].invoke()
	with zipfile.ZipFile(path) as archive:assert 'assets/note.typ' not in archive.namelist()


def test_real_drag_preserves_unsaved_shared_tab_and_split_views(app: Application,tmp_path: Path) -> None:
	"""Verify real drag preserves unsaved shared tab and split views.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.geometry('1200x900');app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	tab=app.files.archives.open_member(project,'shared.typ');tab.editor.insert('end-1c','\nUnsaved');app.update()
	source=tab.document.text;app.workspace.split('horizontal');app.update();views=list(tab.views)
	project.changes.mkdir('target');app.files.archives.members.refresh(project,'shared.typ')
	app.dock_host.panels['references'].dock('hidden',persist=False);panel=app.dock_host.panels['archive'];app.update()
	row=str(project.root)+'/shared.typ';target=str(project.root)+'/target'
	panel.tree.see(row);app.update();x,y,w,h=panel.tree.bbox(row);tx,ty,tw,th=panel.tree.bbox(target)
	panel.tree.event_generate('<ButtonPress-1>',x=x+35,y=y+h//2)
	assert panel.drag.origin==row, (panel.drag.start,panel.tree.identify_element(x+35,y+h//2))
	panel.tree.event_generate('<B1-Motion>',x=tx+35,y=ty+th//2,state=256);app.update()
	assert panel.drag.active
	panel.tree.event_generate('<ButtonRelease-1>',x=tx+35,y=ty+th//2);app.update()
	assert not panel.drag.active and tab.document.path==project.root/'target/shared.typ'
	assert tab.document.text==source and tab.document.dirty and list(tab.views)==views
	assert all(view.document.path==tab.document.path for view in views)
	assert not (project.root/'shared.typ').exists() and project.dirty
	assert app.files.archives.save(project)
	with zipfile.ZipFile(path) as archive:assert archive.read('target/shared.typ').decode()==source
	tab.document.undo(0)
	assert tab.document.text!=source and tab.document.path==project.root/'target/shared.typ'


def test_entrypoint_move_preserves_dirty_manifest_and_project_navigation(app: Application,tmp_path: Path) -> None:
	"""Verify entrypoint move preserves dirty manifest and project navigation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive;main=app.active_tab
	manifest=app.files.archives.open_member(project,'typst.toml');manifest.editor.insert('end-1c','\n# Keep editor changes\n');app.update()
	assert app.files.archives.members.move(project,'chapters','drafts')
	assert project.entry=='drafts/main.typ' and main.document.path==project.root/'drafts/main.typ'
	assert 'drafts/main.typ' in manifest.document.text and 'Keep editor changes' in manifest.document.text
	assert all(tab.project_entry==project.root/'drafts/main.typ' for tab in app.tabs)
	assert app.files.archives.save(project)
	with zipfile.ZipFile(path) as archive:
		assert b'Keep editor changes' in archive.read('typst.toml') and 'drafts/main.typ' in archive.namelist()


def test_structure_only_save_all_and_close_prompts(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify structure only save all and close prompts.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	project.changes.mkdir('empty');app.close_tab();assert all(tab.session.archive is None for tab in app.tabs)
	assert app.save_all() and not project.dirty
	with zipfile.ZipFile(path) as archive:assert 'empty/' in archive.namelist()
	project.changes.mkdir('pending')
	monkeypatch.setattr('tyx.ui.controllers.archives.messagebox.askyesnocancel',lambda *args,**kwargs:None)
	app.files.archives.close_project(project);assert project in app.files.archives.projects.values() and project.root.exists()
	monkeypatch.setattr('tyx.ui.controllers.archives.messagebox.askyesnocancel',lambda *args,**kwargs:False)
	app.files.archives.close_project(project);assert not project.root.exists()
	with zipfile.ZipFile(path) as archive:assert 'pending/' not in archive.namelist()


def test_delete_cancel_and_invalid_cross_project_drop_keep_files(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify delete cancel and invalid cross project drop keep files.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	monkeypatch.setattr('tyx.ui.controllers.archive_members.messagebox.askyesno',lambda *args,**kwargs:False)
	assert not app.files.archives.members.delete(project,'notes.md') and 'notes.md' in project.names
	other=tmp_path/'other.typz';make_archive(other);app.open_path(other)
	wait_for(app,lambda:len(app.files.archives.projects)==2);second=app.active_tab.session.archive
	panel=app.dock_host.panels['archive'];assert not panel.drag.drop(str(project.root)+'/notes.md',str(second.root))
	assert 'notes.md' in project.names and not project.dirty and not second.dirty


def test_multiple_file_picker_returns_selected_files(app: Application,tmp_path: Path) -> None:
	"""Verify multiple file picker returns selected files.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tyx.ui.dialogs.files import FileDialog
	one=tmp_path/'one.txt';one.write_text('One');two=tmp_path/'two.txt';two.write_text('Two')
	dialog=FileDialog(app,initialdir=tmp_path,multiple=True);dialog.deiconify()
	wait_for(app,lambda:not dialog.busy and bool(dialog.entries))
	rows=[row for row,item in dialog.entries.items() if item.path in (one,two)]
	assert len(rows)==2;dialog.tree.selection_set(rows);dialog.accept()
	assert set(dialog.selected_paths)=={str(one),str(two)}


def test_moving_open_image_updates_viewer_source_and_preserves_archive_bytes(app: Application,tmp_path: Path) -> None:
	"""Verify moving open image updates viewer source and preserves archive bytes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.services.test_images import make_image
	asset=tmp_path/'image.png';make_image(asset,(80,60));path=tmp_path/'sample.typz'
	values=make_archive(path);values['assets/image.png']=asset.read_bytes();make_archive(path,members=values)
	app.deiconify();app.open_path(path);wait_for(app,lambda:app.active_tab.session.archive is not None)
	project=app.active_tab.session.archive;tab=app.files.archives.open_member(project,'assets/image.png')
	wait_for(app,lambda:bool(tab.image_pane.photos));service=tab.session.backend;version=service.version
	assert app.files.archives.members.move(project,'assets/image.png','image.png')
	assert service.path==project.root/'image.png' and tab.document.path==service.path
	wait_for(app,lambda:service.version>version and bool(tab.image_pane.photos))
	assert not service.error and app.files.archives.save(project)
	with zipfile.ZipFile(path) as archive:assert archive.read('image.png')==asset.read_bytes() and 'assets/image.png' not in archive.namelist()


def test_folder_drop_moves_subtree_and_manifest_entrypoint(app: Application,tmp_path: Path) -> None:
	"""Verify folder drop moves subtree and manifest entrypoint.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	project.changes.mkdir('target');app.files.archives.members.refresh(project)
	panel=app.dock_host.panels['archive']
	assert panel.drag.drop(str(project.root)+'/chapters',str(project.root)+'/target')
	assert project.entry=='target/chapters/main.typ' and app.document.path==project.root/project.entry
	assert not panel.drag.drop(str(project.root)+'/target',str(project.root)+'/target/chapters')


def test_application_close_cannot_discard_structure_changes_silently(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify application close cannot discard structure changes silently.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	project.changes.mkdir('pending');app.close_tab()
	monkeypatch.setattr('tyx.ui.controllers.archives.messagebox.askyesnocancel',lambda *args,**kwargs:None)
	app.close();assert app.winfo_exists() and project.root.exists() and project.dirty
