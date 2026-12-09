"""Pending disk reads and help failures preserve current user edits/state."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


import webbrowser
from concurrent.futures import Future
from tests.ui.test_gui import app,pytestmark
from tyx.ui.dialogs.external import ExternalReview
from tyx.services.file_observer import read_snapshot
from tyx.core.merge import CONFLICT_LINES
from tyx.ui.dialogs.help import HelpBook, MarkdownWindow
from tyx.ui.controllers import build as app_module


def review(app: Application,tmp_path: Path) -> Any:
	"""Review the quality 230 GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	path=tmp_path/'main.typ';path.write_text('Base\n');app.open_path(path);app.update()
	return ExternalReview(app,app.active_tab,read_snapshot(path)),path


def test_merge_keeps_edits_entered_during_disk_verification(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify merge keeps edits entered during disk verification.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog,path=review(app,tmp_path);callbacks=[]
	monkeypatch.setattr(app.external_files,'read',lambda tab,callback:callbacks.append(callback))
	dialog.accept();assert dialog.busy
	dialog.merged.insert('end-1c','Latest manual edit\n')
	callbacks.pop()(read_snapshot(path))
	assert app.document.text=='Base\nLatest manual edit\n' and not dialog.winfo_exists()


def test_new_conflict_markers_during_verification_are_not_applied(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify new conflict markers during verification are not applied.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog,path=review(app,tmp_path);callbacks=[]
	monkeypatch.setattr(app.external_files,'read',lambda tab,callback:callbacks.append(callback))
	dialog.accept();dialog.merged.insert('end-1c',CONFLICT_LINES[0]+'\n')
	callbacks.pop()(read_snapshot(path))
	assert dialog.winfo_exists() and 'Resolve' in dialog.message.cget('text')
	assert app.document.text=='Base\n'
	dialog.destroy()


def test_closing_document_closes_its_review_and_cancels_pending_reads(app: Application,tmp_path: Path) -> None:
	"""Verify closing document closes its review and cancels pending reads.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	dialog,path=review(app,tmp_path);tab=app.active_tab
	tab.external_review_window=dialog
	pending=Future();app.external_files.actions[pending]=(tab,tab.document,lambda snapshot:None)
	app.close_tab();app.update()
	assert not dialog.winfo_exists() and pending.cancelled()
	assert not app.external_files.actions and tab not in app.tabs


def test_help_bad_url_and_browser_failure_report_without_crashing(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify help bad URL and browser failure report without crashing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	window=app.help()
	try:
		window.follow('http://[');assert window.message.get()
		monkeypatch.setattr(webbrowser,'open',lambda target:(_ for _ in ()).throw(webbrowser.Error('No browser')))
		window.follow('https://example.org');assert 'No browser' in window.message.get()
		monkeypatch.setattr(webbrowser,'open',lambda target:False)
		window.follow('https://example.org');assert 'No web browser' in window.message.get()
	finally:window.destroy()


def test_missing_help_history_page_keeps_current_page_and_index(app: Application,tmp_path: Path) -> None:
	"""Verify missing help history page keeps current page and index.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path/'instructions.md').write_text('# Home\n- [Topic](topic.md)\n')
	(tmp_path/'topic.md').write_text('# Topic\n')
	window=MarkdownWindow(app,HelpBook(tmp_path))
	try:
		window.follow('topic.md');index=window.history_index
		(tmp_path/'instructions.md').unlink();window.back()
		assert window.current_page=='topic.md' and window.history_index==index
		assert 'Cannot open' in window.message.get()
	finally:window.destroy()


def test_build_unknown_home_error_does_not_disable_build_button(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify build unknown home error does not disable build button.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	errors=[];app.preferences.build_command='echo test'
	monkeypatch.setattr(app,'save_all',lambda:True)
	monkeypatch.setattr(app_module,'build_spec',lambda *args:(_ for _ in ()).throw(RuntimeError('Unknown home')))
	monkeypatch.setattr(app_module.messagebox,'showerror',lambda *args,**kwargs:errors.append(args))
	app.build_document()
	assert errors and app.builder.future is None
	assert 'disabled' not in app.toolbar_buttons['Build'].state()
