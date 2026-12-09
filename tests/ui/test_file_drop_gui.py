"""Native drop bindings, pane routing and archive-copy behavior."""
from __future__ import annotations
from pathlib import Path
from types import SimpleNamespace
from typing import Any, TYPE_CHECKING
import tkinter as tk
import pytest
from tests.ui.test_gui import app,wait_for,pytestmark
from tests.services.test_typz import make_archive
from tyx.services.typz import zipfile
from tyx.ui.file_icons import file_icon_key

if TYPE_CHECKING:
	from tyx.ui.app import Application


def native_drop(widget: tk.Misc, paths: list[Path], x: int, y: int) -> str:
	"""Invoke the registered Tcl receiver with native DND_Files fields.

	Parameters
	----------
	widget : tkinter.Misc
		Registered drop target.
	paths : list of pathlib.Path
		Files delivered by the native extension.
	x : int
		Root horizontal coordinate.
	y : int
		Root vertical coordinate.

	Returns
	-------
	str
		Native drop action.
	"""
	command=widget.tk.call('bind',str(widget),'<<Drop>>').split()[0]
	values=('copy',('copy','move'),1,'DND_Files',('DND_Files',),('DND_Files',),('DND_Files',),tuple(str(path) for path in paths),'<<Drop>>',('DND_Files',),(),('DND_Files',),'DND_Files',('DND_Files',),('DND_Files',),str(widget),x,y)
	return widget.tk.call(command,*values)


def row_position(panel: Any, row: str) -> tuple[int,int]:
	"""Return the row position for the file drop GUI.

	Parameters
	----------
	panel : object
		Dockable panel to update or inspect.
	row : str
		Row index or item identifier used by the layout.

	Returns
	-------
	tuple[int, int]
		The row position for the file drop GUI.
	"""
	panel.tree.see(row);panel.update();x,y,width,height=panel.tree.bbox(row)
	return panel.tree.winfo_rootx()+x+40,panel.tree.winfo_rooty()+y+height//2


def test_native_drops_open_multiple_files_in_the_pointed_pane(app: Application,tmp_path: Path) -> None:
	"""Verify native drops open multiple files in the pointed pane.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	app.deiconify();app.update();assert app.file_drops.available,app.file_drops.error
	assert app.tk.call('package','present','tkdnd')
	for sequence in ('<<DropEnter>>','<<DropPosition>>'):
		assert '%D' not in app.tk.call('bind',str(app.workspace),sequence)
	common=app.tk.call('tkdnd::generic::FindWindowWithCommonTypes',str(app.editor),('text/uri-list',))
	assert str(app.workspace) in str(common)
	first=app.active_view;app.workspace.split('horizontal');second=app.active_view;app.update()
	paths=[tmp_path/'has spaces {and braces} α.typ',tmp_path/'100% note.md']
	for path in paths:path.write_text('Dropped source',encoding='utf-8')
	x=first.editor.winfo_rootx()+20;y=first.editor.winfo_rooty()+20
	assert native_drop(app.workspace,paths,x,y)=='copy'
	assert all(tab.document.path not in paths for tab in app.tabs)
	app.update();assert all(any(tab.document.path==path for tab in app.tabs) for path in paths)
	assert app.document.path==paths[-1] and app.active_view is not second
	assert next(leaf for leaf in app.workspace.leaves() if leaf.view is second).view.document.path is None
	assert all(path.read_text()=='Dropped source' for path in paths)


def test_archive_drop_uses_pointed_folder_and_preserves_disk_until_save(app: Application,tmp_path: Path) -> None:
	"""Verify archive drop uses pointed folder and preserves disk until save.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);before=path.read_bytes();app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	panel=app.dock_host.panels['archive'];panel.select_member(project,'chapters/main.typ')
	added=tmp_path/'dropped {data} α.txt';added.write_text('Original external data',encoding='utf-8')
	x,y=row_position(panel,str(project.root)+'/assets')
	assert native_drop(panel.tree,[added],x,y)=='copy';app.update()
	name='assets/'+added.name
	assert (project.root/name).read_text()=='Original external data' and project.dirty
	assert name in project.names and 'chapters/'+added.name not in project.names
	assert path.read_bytes()==before and added.read_text()=='Original external data'
	assert app.files.archives.save(project)
	with zipfile.ZipFile(path) as archive:assert archive.read(name)==added.read_bytes()
	panel.dock('floating');app.update();assert panel.floating
	assert app.file_drops.archive_window==str(panel.tree.winfo_toplevel())!=str(app)
	other=tmp_path/'floating.txt';other.write_text('Floating panel')
	x,y=row_position(panel,str(project.root)+'/chapters/main.typ')
	assert native_drop(panel.tree,[other],x,y)=='copy';app.update()
	assert 'chapters/floating.txt' in project.names


def test_archive_drop_collision_is_atomic_and_does_not_open_tabs(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify archive drop collision is atomic and does not open tabs.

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
	panel=app.dock_host.panels['archive'];original=(project.root/'shared.typ').read_bytes()
	conflict=tmp_path/'shared.typ';conflict.write_text('Must not replace')
	fresh=tmp_path/'fresh.typ';fresh.write_text('Must not be partially added');errors=[]
	monkeypatch.setattr('tyx.ui.controllers.archive_members.messagebox.showerror',lambda *args,**kwargs:errors.append(args))
	x,y=row_position(panel,str(project.root));count=len(app.tabs)
	assert native_drop(panel.tree,[fresh,conflict],x,y)=='copy';app.update()
	assert errors and (project.root/'shared.typ').read_bytes()==original
	assert 'fresh.typ' not in project.names and len(app.tabs)==count and not project.dirty


def test_invalid_drop_and_closed_destination_are_rejected(app: Application,tmp_path: Path) -> None:
	"""Verify invalid drop and closed destination are rejected.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	app.deiconify();app.update();drops=app.file_drops
	event=SimpleNamespace(data=str(tmp_path),x_root=0,y_root=0)
	assert drops.open_drop(event)=='refuse_drop' and not drops.pending
	assert drops.archive_drop(event)=='refuse_drop'
	assert drops.paths('{unterminated')==[]
	path=tmp_path/'sample.typz';make_archive(path);app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	panel=app.dock_host.panels['archive'];file=tmp_path/'late.txt';file.write_text('Late drop')
	x,y=row_position(panel,str(project.root))
	assert native_drop(panel.tree,[file],x,y)=='copy'
	app.files.archives.close_project(project);app.update();assert not project.root.exists()


def test_archive_icons_identify_folders_and_file_types_and_are_reused(app: Application,tmp_path: Path) -> None:
	"""Verify archive icons identify folders and file types and are reused.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	panel=app.dock_host.panels['archive'];root=str(project.root)
	for name,key in (('','typz'),('chapters','folder'),('shared.typ','typst'),('notes.md','markdown'),('assets/unopened.bin','file')):
		assert panel.tree.item(root+('/'+name if name else ''),'image')==(str(panel.icons[key]),)
	assert file_icon_key('Picture.SVG')=='image' and file_icon_key('document.PDF')=='pdf'
	images=dict(panel.icons);panel.populate();assert panel.icons==images


def test_native_extension_failure_preserves_normal_editing_and_cleanup(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify native extension failure preserves normal editing and cleanup.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tkinterdnd2 import TkinterDnD
	from tyx.ui.controllers.file_drop import FileDropController
	def unavailable(root: Any) -> None:
		"""Return the unavailable for the file drop GUI.

		Parameters
		----------
		root : object
			Root directory or owning application for this operation.
		"""
		raise RuntimeError('Native extension unavailable')
	monkeypatch.setattr(TkinterDnD,'require',unavailable)
	drops=FileDropController(app)
	assert not drops.available and 'Native extension unavailable' in drops.error
	app.editor.insert('1.0','Normal editing');assert 'Normal editing' in app.document.text
	calls=[];app.file_drops.defer(lambda:calls.append('late drop'))
	app.file_drops.close();app.update();assert not calls and not app.file_drops.pending
