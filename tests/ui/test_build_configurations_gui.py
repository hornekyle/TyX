"""Named profile controls and native archive builds in normal PDF tabs."""
from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
import pymupdf
import pytest
from tests.ui.test_gui import app,wait_for,pytestmark
from tests.services.test_typz import make_archive
from tyx.settings.build_configurations import BUILD_DEFAULTS
from tyx.settings.preferences import Preferences

if TYPE_CHECKING:
	from tyx.ui.app import Application


def test_toolbar_and_menu_share_persistent_configuration_selection(app: Application) -> None:
	"""Verify toolbar and menu share persistent configuration selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	profiles={'Draft':dict(BUILD_DEFAULTS,build_command='echo draft'),'Native':dict(BUILD_DEFAULTS,build_method='typst',render_threads=2,render_figures=False)}
	app.preferences.save(build_configurations=profiles,active_build_configuration='Draft');app.builds.refresh_configurations()
	selector=app.builds.selector;menu=app.builds.configuration_menu
	assert tuple(selector.cget('values'))==('Draft','Native')
	assert all(item['type']=='radiobutton' for item in menu.items)
	selector.set('Native');selector.event_generate('<<ComboboxSelected>>');app.update()
	assert app.preferences.active_build_configuration=='Native' and app.preferences.build_method=='typst' and not app.preferences.render_figures
	menu.invoke('Draft');app.update()
	assert selector.get()=='Draft' and app.preferences.build_command=='echo draft'
	assert Preferences(app.preferences.path).active_build_configuration=='Draft'
	children=app.toolbar.pack_slaves();assert children.index(selector)==children.index(app.toolbar_buttons['Build'])+1


def test_preferences_copy_rename_apply_and_cancel_keep_all_settings(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify preferences copy rename apply and cancel keep all settings.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog=app.show_preferences('Build');editor=dialog.build_profiles
	dialog.command.set('echo custom');dialog.directory.set('../build');dialog.preview_root.set('..');dialog.render_figures.set(False);dialog.render_inline_commands.set(False);dialog.render_threads.set('2')
	monkeypatch.setattr('tyx.ui.dialogs.build_profiles.simpledialog.askstring',lambda *args,**kwargs:'Copied')
	editor.duplicate();assert editor.current=='Copied'
	assert editor.profiles['Copied']['build_directory']=='../build' and editor.profiles['Copied']['render_threads']==2
	editor.method.set('python-typst (PDF tab)')
	monkeypatch.setattr('tyx.ui.dialogs.build_profiles.simpledialog.askstring',lambda *args,**kwargs:'Release')
	editor.rename();assert editor.current=='Release' and 'Copied' not in editor.profiles
	assert dialog.apply(True)
	prefs=Preferences(app.preferences.path)
	assert prefs.active_build_configuration=='Release' and prefs.build_method=='typst'
	assert prefs.build_configurations['Release']['preview_root']=='..' and not prefs.render_inline_commands
	assert app.builds.selector.get()=='Release'
	before=prefs.build_configurations
	dialog=app.show_preferences('Build');dialog.command.set('not saved');dialog.build_profiles.delete();dialog.destroy()
	assert app.preferences.build_configurations==before


def native_profile(app: Application) -> None:
	"""Return the native profile for the build configurations GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.preferences.save(build_configurations={'Native':dict(BUILD_DEFAULTS,build_method='typst',preview_root='missing-root',build_directory='missing-directory')},active_build_configuration='Native')
	app.builds.refresh_configurations()


def test_native_archive_build_saves_changes_opens_pdf_and_reuses_tab(app: Application,tmp_path: Path) -> None:
	"""Verify native archive build saves changes opens PDF and reuses tab.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'source.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive
	tab=app.files.archives.open_member(project,'shared.typ');tab.editor.insert('end-1c','\nNative archive edit');app.update();native_profile(app)
	app.toolbar_buttons['Build'].invoke();assert app.builds.native.busy
	wait_for(app,lambda:not app.builds.native.busy and app.active_tab.session.file_type=='pdf')
	pdf=app.active_tab;output=pdf.document.path;assert output.exists() and not output.is_relative_to(project.root)
	assert pdf.document.read_only and pdf.session.archive is None and not tab.document.dirty
	with pymupdf.open(output) as document:assert 'Native archive edit' in ''.join(page.get_text() for page in document)
	assert not any(name.endswith('.pdf') for name in project.names)
	assert str(output) not in app.preferences.recent_files and 'disabled' not in app.toolbar_buttons['Build'].state()
	wait_for(app,lambda:pdf.session.pdf.info is not None)
	pdf.pdf_pane.set_zoom(200);pdf.pdf_pane.relayout();count=len(app.tabs);version=pdf.session.pdf.version
	app.build_document();assert app.builds.native.busy,(app.status.get(),app.builds.source(),app.preferences.build_method)
	wait_for(app,lambda:not app.builds.native.busy)
	assert 'python-typst build succeeded.' in app.build_output,app.build_output
	assert len(app.tabs)==count and app.active_tab is pdf and pdf.document.path==output
	wait_for(app,lambda:pdf.session.pdf.version>version);assert pdf.zoom==200


def test_archive_rebuild_refreshes_visible_pdf_without_switching_panes(app: Application,tmp_path: Path) -> None:
	"""Verify archive rebuild refreshes visible PDF without switching panes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'source.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);source=app.active_tab;native_profile(app)
	app.build_document();wait_for(app,lambda:not app.builds.native.busy and app.active_tab.session.file_type=='pdf')
	pdf=app.active_tab;wait_for(app,lambda:pdf.session.pdf.info is not None)
	app.workspace.split('horizontal');pdf_view=app.active_view;pdf_view.pdf_pane.set_zoom(180)
	app.workspace.focus(next(app.workspace.leaves()).view);app.activate_tab(source)
	source_view=app.active_view;source_view.focus_editor();source_view.editor.insert('end-1c','\nRebuilt with source pane active')
	app.update();assert app.active_view is source_view
	views=tuple(leaf.view for leaf in app.workspace.leaves());version=pdf.session.pdf.version;count=len(app.tabs)
	app.build_document();assert app.builds.native.busy
	wait_for(app,lambda:not app.builds.native.busy and pdf.session.pdf.version>version)
	assert app.active_view is source_view and app.active_tab is source
	assert tuple(leaf.view for leaf in app.workspace.leaves())==views and len(app.tabs)==count
	assert pdf_view.document is pdf.document and pdf_view.zoom==180
	with pymupdf.open(pdf.document.path) as document:assert 'Rebuilt with source pane active' in ''.join(page.get_text() for page in document)


def test_native_build_is_independent_of_archive_tab_lifetime(app: Application,tmp_path: Path) -> None:
	"""Verify native build is independent of archive tab lifetime.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'source.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);project=app.active_tab.session.archive;native_profile(app)
	app.build_document();assert app.builds.native.busy
	app.files.archives.close_project(project);assert not project.root.exists()
	wait_for(app,lambda:not app.builds.native.busy and app.active_tab.session.file_type=='pdf')
	assert app.active_tab.document.path.exists() and app.builds.source()==(path,True)


def test_native_failure_keeps_previous_pdf_and_reports_error(app: Application,tmp_path: Path) -> None:
	"""Verify native failure keeps previous PDF and reports error.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'source.typz';make_archive(path);app.deiconify();app.open_path(path)
	wait_for(app,lambda:app.active_tab.session.archive is not None);main=app.active_tab;native_profile(app)
	app.build_document();wait_for(app,lambda:not app.builds.native.busy and app.active_tab.session.file_type=='pdf')
	output=app.document.path;before=output.read_bytes();app.activate_tab(main)
	main.editor.insert('end-1c','\n#unknown-build-function()');app.update();app.build_document()
	wait_for(app,lambda:not app.builds.native.busy)
	assert output.read_bytes()==before and 'unknown-build-function' in app.build_output and 'failed' in app.status.get().lower()
	assert 'chapters/main.typ:' in app.build_output and '^' in app.build_output
