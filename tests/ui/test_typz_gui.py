"""Archive projects appear in docks and use ordinary editable document tabs."""
from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
import pytest
from tests.ui.test_gui import app,wait_for,pytestmark
from tests.services.test_typz import make_archive
from tyx.services.typz import zipfile

if TYPE_CHECKING:
	from tyx.ui.app import Application


def test_archive_open_browser_tabs_save_and_reopen(app: Application,tmp_path: Path) -> None:
	"""Verify archive open browser tabs save and reopen.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path,compressed=True);app.deiconify()
	app.open_path(path);wait_for(app,lambda:app.active_tab.session.archive is not None)
	project=app.active_tab.session.archive;main=app.active_tab
	assert main.document.path==project.root/project.entry and main.document.text.startswith('#include')
	panel=app.dock_host.panels['archive'];assert panel.position!='hidden'
	assert panel.tree.selection()==(str(project.root)+'/'+project.entry,)
	assert any(name=='assets/unopened.bin' for _,name in panel.entries.values())
	row=next(row for row,(_,name) in panel.entries.items() if name=='shared.typ')
	panel.tree.selection_set(row);panel.tree.focus_force();panel.tree.event_generate('<Return>');app.update()
	shared=app.active_tab;assert shared is not main and shared.session.archive is project
	shared.editor.insert('end-1c','\nShared edit');app.update()
	app.files.archives.open_member(project,'notes.md');notes=app.active_tab
	assert notes.session.file_type=='markdown' and notes.session.archive is project
	notes.editor.insert('end-1c','\nNote edit');app.update()
	assert app.save()
	with zipfile.ZipFile(path) as archive:
		assert b'Shared edit' in archive.read('shared.typ') and b'Note edit' in archive.read('notes.md')
		assert archive.read('assets/unopened.bin')==bytes(range(256))
	assert not notes.document.dirty and not shared.document.dirty
	count=len(app.tabs);app.files.archives.open_member(project,'shared.typ');assert len(app.tabs)==count and app.active_tab is shared
	app.open_path(path);assert len(app.tabs)==count and app.active_tab is main
	assert str(project.root) not in str(app.preferences.recent_files) and str(path) in app.preferences.recent_files
	assert project.path.name in shared.session.display_name


def test_archive_manifest_plain_tab_and_failed_save_preserve_edits(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify archive manifest plain tab and failed save preserve edits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'sample.typz';make_archive(path);original=path.read_bytes();app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	tab=app.files.archives.open_member(project,'typst.toml');app.update()
	assert tab.session.file_type=='text' and tab.session.archive is project
	assert not tab.editor.equation_widgets and tab.document.text.startswith('# Keep this comment')
	# Use the canonical document operation so this test is independent of selection insertion semantics.
	tab.document.replace(0,len(tab.document.text),'[project]\nentrypoint="missing.typ"');app.document_changed(tab)
	errors=[]
	monkeypatch.setattr('tyx.ui.controllers.archives.messagebox.showerror',lambda *args,**kwargs:errors.append(args))
	assert not app.save() and errors and tab.document.dirty and path.read_bytes()==original


def test_archive_conflict_save_as_and_split_lifetime(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify archive conflict save as and split lifetime.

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
	app.workspace.split('horizontal');app.update()
	assert all(view.session.archive is project for view in app.active_tab.views)
	app.editor.insert('end-1c','\nChanged');app.update();path.write_bytes(b'external replacement')
	monkeypatch.setattr('tyx.ui.controllers.archives.messagebox.showerror',lambda *args,**kwargs:None)
	assert not app.save() and app.document.dirty
	copy=tmp_path/'copy.typz';assert app.files.archives.save(project,copy)
	assert project.path==copy and path.read_bytes()==b'external replacement'
	app.new();app.update();assert project.root.exists()
	app.files.archives.open_member(project,project.entry);assert 'Changed' in app.document.text


def test_archive_pdf_uses_existing_viewer_and_rooted_navigation(app: Application,tmp_path: Path) -> None:
	"""Verify archive PDF uses existing viewer and rooted navigation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.services.test_pdf import make_pdf
	pdf=tmp_path/'embedded.pdf';make_pdf(pdf)
	path=tmp_path/'sample.typz';values=make_archive(path);values['manual.pdf']=pdf.read_bytes();make_archive(path,members=values)
	app.deiconify();app.open_path(path);wait_for(app,lambda:app.active_tab.session.archive is not None)
	project=app.active_tab.session.archive
	tab=app.files.archives.open_member(project,'manual.pdf')
	assert tab.document.read_only and tab.session.archive is project
	wait_for(app,lambda:tab.session.pdf.info is not None)
	assert len(tab.session.pdf.info.sizes)==3


def test_archive_close_project_releases_members_after_normal_checks(app: Application,tmp_path: Path) -> None:
	"""Verify archive close project releases members after normal checks.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	app.files.archives.open_member(project,'shared.typ')
	app.files.archives.close_project(project);app.update()
	assert not project.root.exists() and not app.files.archives.projects
	assert all(tab.session.archive is None for tab in app.tabs)
	assert not app.dock_host.panels['archive'].entries
