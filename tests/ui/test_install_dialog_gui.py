"""Maintenance review precedes writes and remains responsive off-thread."""
from __future__ import annotations
from pathlib import Path
from typing import Any, TYPE_CHECKING
import threading
import sys
from tests.ui.test_gui import app,wait_for,pytestmark
from tyx.ui.dialogs.install import InstallDialog,UninstallDialog
from tyx.ui.dialogs import install as ui
from tyx.platform.installation import InstallResult,install_paths
from tyx.platform.dependencies import PythonReport,PackageStatus
from tyx.platform.maintenance import MaintenancePlan,WorkItem,UninstallResult

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


def fake_plan(python: str='', *, paths: Any=None, settings: Path | None=None, uninstall: bool=False) -> MaintenancePlan:
	"""Create a plan test fixture.

	Parameters
	----------
	python : str, optional
		Selected Python interpreter executable.
	paths : object, optional
		Resolved file locations used by the operation.
	settings : Path | None, optional
		Configuration values controlling the operation.
	uninstall : bool, optional
		Whether to enable uninstall for this operation.

	Returns
	-------
	MaintenancePlan
		Fixture or simulated result consumed by the test.
	"""
	paths=paths or install_paths();selected=Path(python or sys.executable)
	report=PythonReport(selected,'3.12',str(selected),(PackageStatus('typst','Missing/unavailable','','Install manually'),),('typst missing',))
	return MaintenancePlan('uninstall' if uninstall else 'install',paths,selected,None if uninstall else report,(WorkItem('File',str(paths.archive),'Remove' if uninstall else 'Create'),),(),settings=settings)


def test_review_warns_and_requires_explicit_install(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify review warns and requires explicit install.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setenv('HOME',str(tmp_path));calls=[]
	monkeypatch.setattr(ui,'review_install',fake_plan)
	def install(**kwargs: Any) -> InstallResult:
		"""Install the install dialog GUI.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		InstallResult
			Fixture or simulated result consumed by the test.
		"""
		assert threading.current_thread() is not threading.main_thread()
		calls.append(kwargs);return InstallResult(kwargs['plan'].paths,kwargs['plan'].python)
	monkeypatch.setattr(ui,'install_application',install)
	dialog=InstallDialog(app);dialog.deiconify();wait_for(app,lambda:dialog.plan is not None)
	assert not calls and dialog.work.get_children() and dialog.packages.get_children()
	assert 'Warnings' in dialog.status.cget('text') and not dialog.install_button.instate(['disabled'])
	dialog.install_button.invoke();wait_for(app,lambda:dialog.future is None)
	assert calls[0]['plan'].python==Path(sys.executable)
	assert 'Installed TyX' in dialog.status.cget('text');dialog.cancel()


def test_cancel_during_scan_never_installs(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify cancel during scan never installs.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	started=threading.Event();release=threading.Event();writes=[]
	def scan(*args: Any,**kwargs: Any) -> MaintenancePlan:
		"""Scan the install dialog GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		MaintenancePlan
			Fixture or simulated result consumed by the test.
		"""
		started.set();release.wait(5);return fake_plan(*args,**kwargs)
	monkeypatch.setattr(ui,'review_install',scan)
	monkeypatch.setattr(ui,'install_application',lambda **kwargs:writes.append(kwargs))
	dialog=InstallDialog(app);dialog.deiconify();wait_for(app,started.is_set)
	processed=[];app.after_idle(lambda:processed.append(True));app.update();assert processed
	dialog.cancel();release.set();app.update()
	assert dialog.closed and dialog.timer is None and not writes


def test_changed_interpreter_is_rescanned_before_install(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify changed interpreter is rescanned before install.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setattr(ui,'review_install',fake_plan);received=[]
	chosen=str(tmp_path/'Other Python/python')
	monkeypatch.setattr(ui.file_dialogs,'askopenfilename',lambda **kwargs:chosen)
	def install(**kwargs: Any) -> InstallResult:
		"""Install the install dialog GUI.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		InstallResult
			Fixture or simulated result consumed by the test.
		"""
		received.append(kwargs['plan'].python);return InstallResult(kwargs['plan'].paths,kwargs['plan'].python)
	monkeypatch.setattr(ui,'install_application',install)
	dialog=InstallDialog(app);wait_for(app,lambda:dialog.plan is not None)
	dialog.choose_python();assert dialog.plan is None and dialog.install_button.instate(['disabled'])
	wait_for(app,lambda:dialog.plan is not None and str(dialog.plan.python)==chosen)
	dialog.install_button.invoke();wait_for(app,lambda:dialog.future is None)
	assert received==[Path(chosen)];dialog.cancel()


def test_uninstall_review_and_optional_settings_removal(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify uninstall review and optional settings removal.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	calls=[]
	monkeypatch.setattr(ui,'review_uninstall',lambda **kwargs:fake_plan(uninstall=True,**kwargs))
	def uninstall(plan: MaintenancePlan) -> UninstallResult:
		"""Uninstall the install dialog GUI.

		Parameters
		----------
		plan : MaintenancePlan
			Reviewed work plan describing the authorized file changes.

		Returns
		-------
		UninstallResult
			Fixture or simulated result consumed by the test.
		"""
		calls.append(plan)
		if plan.settings:plan.settings.unlink(missing_ok=True)
		return UninstallResult((plan.settings,) if plan.settings else ())
	monkeypatch.setattr(ui,'uninstall_application',uninstall)
	dialog=UninstallDialog(app);wait_for(app,lambda:dialog.plan is not None)
	assert dialog.install_button.cget('text')=='Uninstall' and not calls
	dialog.cancel();assert not calls
	dialog=UninstallDialog(app);wait_for(app,lambda:dialog.plan is not None)
	dialog.settings_option.invoke();wait_for(app,lambda:dialog.plan is not None and dialog.plan.settings is not None)
	dialog.install_button.invoke();wait_for(app,lambda:dialog.future is None)
	assert calls and app.preferences.store.suspended
	app.preferences.save();assert not app.preferences.path.exists()
	dialog.cancel()


def test_windows_success_shows_shortcut_and_can_open_start_menu_folder(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify windows success shows shortcut and can open start menu folder.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import os
	from tyx.platform.installation import InstallPaths
	paths=InstallPaths(tmp_path/'TyX/tyx.pyz',tmp_path/'Redirected Programs/TyX.lnk',tmp_path/'TyX/tyx.ico',None,'win32')
	monkeypatch.setattr(ui,'install_paths',lambda:paths);monkeypatch.setattr(ui,'review_install',fake_plan)
	monkeypatch.setattr(ui,'install_application',lambda **kwargs:InstallResult(paths,kwargs['plan'].python))
	opened=[];monkeypatch.setattr(os,'startfile',lambda path:opened.append(path),raising=False)
	dialog=InstallDialog(app);wait_for(app,lambda:dialog.plan is not None)
	assert dialog.start_menu_button.instate(['disabled'])
	dialog.install_button.invoke();wait_for(app,lambda:dialog.future is None)
	assert str(paths.desktop) in dialog.status.cget('text') and 'All apps' in dialog.status.cget('text')
	assert not dialog.start_menu_button.instate(['disabled'])
	dialog.start_menu_button.invoke();assert opened==[str(paths.desktop.parent)]
	dialog.cancel()
