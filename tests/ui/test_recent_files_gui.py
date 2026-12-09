"""File menu history opens tabs, respects zero, and handles unavailable files."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,pytestmark
from tyx.settings.preferences import Preferences
from tyx.ui.dialogs.preferences import PreferencesDialog


def make_files(tmp_path: Path) -> Any:
	"""Create a files test fixture.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	paths=[tmp_path/name for name in ('first.typ','second.typ','third.typ')]
	for path in paths:path.write_text(path.stem)
	return paths


def test_history_mru_menu_open_and_save_as(app: Application,tmp_path: Path) -> None:
	"""Verify history mru menu open and save as.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	a,b,c=make_files(tmp_path);app.preferences.save(recent_file_limit=2)
	app.open_path(a);first=app.active_tab;app.open_path(b)
	assert app.preferences.recent_files==[str(b),str(a)]
	menu=app.recent_menu;assert 'second.typ' in menu.entrycget(0,'label')
	app.recent_menu.invoke(1)
	assert app.active_tab is first and app.preferences.recent_files==[str(a),str(b)]
	app.open_path(c)
	assert app.preferences.recent_files==[str(c),str(a)]
	destination=tmp_path/'saved & renamed.typ';assert app.save_to(destination)
	assert app.preferences.recent_files==[str(destination),str(c)]
	assert '&' in app.recent_menu.entrycget(0,'label')
	assert Preferences(app.preferences.path).recent_files==app.preferences.recent_files
	app.recent_menu.invoke('Clear Recent Files')
	assert Preferences(app.preferences.path).recent_files==[]


def test_zero_preference_clears_disables_and_never_records(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify zero preference clears disables and never records.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	a,b,c=make_files(tmp_path);app.open_path(a)
	dialog=PreferencesDialog(app);dialog.recent_file_limit.set('0');assert dialog.apply();dialog.destroy()
	assert app.file_menu.entrycget('Open Recent','state')=='disabled'
	assert app.preferences.recent_files==[] and Preferences(app.preferences.path).recent_files==[]
	app.open_path(b);app.save_to(c)
	assert app.preferences.recent_files==[] and Preferences(app.preferences.path).recent_files==[]
	dialog=PreferencesDialog(app);dialog.recent_file_limit.set('2');assert dialog.apply();dialog.destroy()
	assert app.file_menu.entrycget('Open Recent','state')=='normal'
	assert app.preferences.recent_files==[]
	app.open_path(a);assert app.preferences.recent_files==[str(a)]


def test_failed_open_does_not_add_or_reorder_history(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify failed open does not add or reorder history.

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
	a,b,c=make_files(tmp_path);app.open_path(a);a.unlink()
	errors=[];monkeypatch.setattr(module.messagebox,'showerror',lambda *args,**kw:errors.append(args))
	assert app.open_path(tmp_path/'missing.typ') is None
	assert app.preferences.recent_files==[str(a)]
	# Missing recent paths still report a normal open error after their tab closes.
	app.close_tab();app.recent_menu.invoke(0)
	assert len(errors)==2 and app.preferences.recent_files==[str(a)]


def test_settings_failure_does_not_break_successful_open(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify settings failure does not break successful open.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	a,b,c=make_files(tmp_path)
	def failed(**kwargs: Any) -> None:
		"""Return the failed for the recent files GUI.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise OSError('read-only settings')
	monkeypatch.setattr(app.preferences,'update',failed)
	assert app.open_path(a) is app.active_tab
	assert app.document.path==a and app.preferences.recent_files==[str(a)]
	assert 'Cannot save recent file history' in app.status.get()
