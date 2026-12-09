"""Bad paths and split-view draft interactions cannot crash or discard edits."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import pytest
from pathlib import Path
from concurrent.futures import Future
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.editor import editing as components
from tyx.ui import app as app_module
from tyx.ui.dialogs.files import FileDialog, FileEntry
from tyx.ui.dialogs.install import InstallDialog


@pytest.mark.parametrize('answer,expected',[(None,'Text $x$'),(False,'Replaced $x$'),(True,'Text $y$')])
def test_replace_all_respects_component_edit_in_another_view(app: Application,monkeypatch: pytest.MonkeyPatch,answer: Any,expected: Any) -> None:
	"""Verify replace all respects component edit in another view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	answer : object
		Test case answer supplied to this regression check.
	expected : object
		Test case expected supplied to this regression check.
	"""
	app.deiconify();set_document(app,'Text $x$')
	first=app.active_view;app.workspace.split('horizontal');second=app.active_view
	app.workspace.focus(first);app.show_find();panel=app.find_panel
	panel.query.set('Text');panel.replacement.set('Replaced');panel.find_all()
	app.workspace.focus(second);second.open_component(app.document.index.equations[0])
	draft=second.draft;draft.code.delete('1.0','end');draft.code.insert('1.0','$y$')
	if answer is True:
		draft.request_preview()
		wait_for(app,lambda:app.render_result(draft.key) is not None)
	app.workspace.focus(first)
	monkeypatch.setattr(components.messagebox,'askyesnocancel',lambda *a,**k:answer)
	panel.replace_all();app.update()
	assert app.document.text==expected
	if answer is None:
		assert second.draft is draft and draft.code.get('1.0','end-1c')=='$y$'
		app.workspace.focus(second);second.cancel_equation()
	else:assert second.draft is None


def test_command_preferences_protect_secondary_view_draft(app: Application) -> None:
	"""Verify command preferences protect secondary view draft.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Text $x$')
	first=app.active_view;app.workspace.split('horizontal');second=app.active_view
	second.open_component(app.document.index.equations[0]);draft=second.draft
	app.workspace.focus(first)
	dialog=app.show_preferences('Inline commands')
	dialog.commands.insert('end','\nnote')
	assert not dialog.apply()
	assert 'Apply or cancel' in dialog.error.cget('text')
	assert app.inline_commands==() and second.draft is draft
	dialog.destroy();app.workspace.focus(second);second.cancel_equation()


@pytest.mark.parametrize('directory',[False,True])
def test_bad_file_dialog_paths_leave_dialog_usable(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch,directory: str | Path) -> None:
	"""Verify bad file dialog paths leave dialog usable.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	directory : str | Path
		Directory used to resolve or store the operation files.
	"""
	dialog=FileDialog(app,initialdir=tmp_path,directory=directory,save=not directory)
	try:
		wait_for(app,lambda:not dialog.busy)
		old=dialog.directory
		dialog.path_text.set('bad\0folder');dialog.enter_path()
		assert 'invalid' in dialog.status.get() and dialog.directory==old
		dialog.filename.set('bad\0name');dialog.accept()
		assert dialog.winfo_exists() and not dialog.result
		with monkeypatch.context() as patch:
			patch.setattr(Path,'expanduser',lambda self:(_ for _ in ()).throw(RuntimeError('Unknown user home')))
			dialog.path_text.set('~missinguser');dialog.enter_path()
			assert 'Unknown user home' in dialog.status.get()
			dialog.filename.set('~missinguser/file.typ');dialog.accept()
			assert 'Unknown user home' in dialog.status.get()
		dialog.filename.set('result.typ' if not directory else str(tmp_path))
		dialog.accept()
		assert dialog.result
	finally:
		if dialog.winfo_exists():dialog.destroy()


def test_unrepresentable_file_dates_do_not_break_listing(app: Application,tmp_path: Path) -> None:
	"""Verify unrepresentable file dates do not break listing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	dialog=FileDialog(app,initialdir=tmp_path)
	try:
		wait_for(app,lambda:not dialog.busy)
		dialog.entries={'0':FileEntry(tmp_path/'odd.typ',False,10,float('inf'))}
		dialog.populate()
		assert dialog.tree.item('0','values')[-1]=='Unknown'
	finally:dialog.destroy()


def test_new_navigation_cancels_queued_directory_scan(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify new navigation cancels queued directory scan.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog=FileDialog(app,initialdir=tmp_path)
	try:
		wait_for(app,lambda:not dialog.busy)
		pending=Future();dialog.future=pending
		next_job=Future();next_job.set_result([])
		monkeypatch.setattr(dialog.pool,'submit',lambda *args:next_job)
		dialog.navigate(tmp_path)
		assert pending.cancelled()
		wait_for(app,lambda:not dialog.busy)
	finally:dialog.destroy()


def test_open_save_resolution_errors_preserve_document(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify open save resolution errors preserve document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app,'Unsaved work');document=app.document
	errors=[];monkeypatch.setattr(app_module.messagebox,'showerror',lambda *args,**kwargs:errors.append(args))
	with monkeypatch.context() as patch:
		patch.setattr(Path,'resolve',lambda *args,**kwargs:(_ for _ in ()).throw(RuntimeError('Symlink loop')))
		assert app.open_path(tmp_path/'loop.typ') is None
		assert not app.save_to(tmp_path/'loop.typ')
	assert len(errors)==2 and app.document is document and document.text=='Unsaved work'
	assert not document.path and document.dirty is False


def test_install_browse_handles_unknown_home(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify install browse handles unknown home.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog=InstallDialog(app)
	try:
		dialog.python_executable.set('~missinguser/python')
		monkeypatch.setattr(Path,'expanduser',lambda self:(_ for _ in ()).throw(RuntimeError('Unknown user home')))
		dialog.choose_python()
		assert 'Unknown user home' in dialog.status.cget('text') and dialog.future is None
	finally:dialog.destroy()
