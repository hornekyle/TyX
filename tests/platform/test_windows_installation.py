"""Verify Windows installation policy and payloads on any host.

Exercise Windows installation policy and payloads without a Windows
machine.
"""
from __future__ import annotations
from typing import Any


import base64
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
import pytest
from PIL import Image
from tyx.platform import installation as inst, windows_installation as win
from tests.platform.test_installation import spy_archive


def environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
	"""Prepare isolated paths and interpreter settings for the test.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	local = tmp_path / 'Local Δ user'
	programs = tmp_path / "Roaming user's Start menu" / 'Programs'
	monkeypatch.setattr(win, 'user_folder', lambda csidl, fallback: {0x1c: local, 0x02: programs}[csidl])
	paths = win.install_paths()
	python = tmp_path / 'My environment' / 'Scripts' / 'python.exe'
	python.parent.mkdir(parents=True)
	python.write_bytes(b'python fixture')
	python.with_name('pythonw.exe').write_bytes(b'windowed fixture')
	monkeypatch.setattr(inst, 'sys', SimpleNamespace(platform='win32', executable=str(python)))
	return paths, python


def test_paths_and_current_python_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify paths and current python fallback.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	assert inst.install_paths() == paths
	assert paths.archive == tmp_path / 'Local Δ user' / 'TyX' / 'tyx.pyz'
	assert paths.desktop.name == 'TyX.lnk' and paths.icon.suffix == '.ico'
	assert paths.mime is None and paths.platform == 'win32'
	assert inst.resolve_python('') == python
	assert inst.resolve_python(None) == python


def test_console_and_gui_interpreters_keep_the_same_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify console and GUI interpreters keep the same environment.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	_, python = environment(tmp_path, monkeypatch)
	assert win.gui_python(python) == python.with_name('pythonw.exe')
	assert win.console_python(python.with_name('pythonw.exe')) == python
	python.with_name('pythonw.exe').unlink()
	assert win.gui_python(python) == python
	python.unlink()
	with pytest.raises(OSError, match='same environment'):
		win.console_python(python.with_name('pythonw.exe'))


def test_pythonw_dependency_check_uses_console_sibling_before_writing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify pythonw dependency check uses console sibling before writing.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	calls = []
	def run(command: str, **options: Any) -> Any:
		"""Simulate a subprocess result for the enclosing test.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		calls.append((command, options))
		return SimpleNamespace(returncode=0, stdout='{"version":[3,14],"missing":[]}', stderr='')
	monkeypatch.setattr(inst.subprocess, 'run', run)
	inst.check_python(python.with_name('pythonw.exe'))
	assert calls[0][0][0] == str(python)
	assert calls[0][1]['shell'] is False
	assert not paths.archive.exists()


def test_ico_includes_small_and_large_windows_sizes() -> None:
	"""Verify ICO includes small and large windows sizes."""
	with Image.open(BytesIO(win.icon_bytes())) as icon:
		assert icon.format == 'ICO'
		assert {(16,16), (32,32), (48,48), (256,256)} <= icon.ico.sizes()


def test_shortcut_script_quotes_paths_and_uses_windowed_interpreter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify shortcut script quotes paths and uses windowed interpreter.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	monkeypatch.setattr(win.shutil, 'which', lambda name: 'powershell.exe')
	calls = []
	def run(command: str, **options: Any) -> Any:
		"""Simulate a subprocess result for the enclosing test.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		assert command[1:5] == ['-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand']
		script = base64.b64decode(command[-1]).decode('utf-16-le')
		calls.append(script)
		assert win.powershell_literal(win.gui_python(python)) in script
		assert '[TyXShortcutIdentity]::Set(' in script and win.APP_ID in script
		assert 'SHGetPropertyStoreFromParsingName' in script and 'System.AppUserModel.ID' in script
		assert '$check.TargetPath' in script and '$check.Arguments' in script
		assert '$link.Arguments=' + win.powershell_literal(win.quoted_path(paths.archive) + ' --') in script
		assert win.powershell_literal(paths.icon)[:-1] in script
		assert options['shell'] is False and options['timeout'] == 30
		match = re.search(r"CreateShortcut\('((?:''|[^'])*)'\)", script)
		Path(match[1].replace("''", "'")).write_bytes(b'Windows shortcut')
		return SimpleNamespace(returncode=0, stdout='', stderr='')
	monkeypatch.setattr(win.subprocess, 'run', run)
	assert win.shortcut_bytes(paths, python) == b'Windows shortcut'
	assert len(calls) == 1 and not paths.archive.exists()
	assert win.powershell_literal("a'b") == "'a''b'"


def test_registration_never_takes_over_defaults_and_quotes_launch_arguments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify registration never takes over defaults and quotes launch arguments.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	entries = win.registry_entries(paths, python)
	commands = [value for path, name, value in entries if path.endswith(r'\shell\open\command')]
	assert commands == [f'"{win.gui_python(python)}" "{paths.archive}" -- "%1"']
	assert (r'Software\Classes\.typ\OpenWithProgids', win.PROG_ID, None) in entries
	assert (r'Software\Classes\.typz', '', win.PROG_ID) in entries
	assert (r'Software\Classes\.typz', 'Content Type', inst.PROJECT_MIME) in entries
	assert (win.CAPABILITIES+r'\FileAssociations', '.typz', win.PROG_ID) in entries
	assert (r'Software\RegisteredApplications', 'TyX', win.CAPABILITIES) in entries
	assert not any('UserChoice' in path or path == r'Software\Classes\.typ' for path, _, _ in entries)
	for bad in ('path"argument', 'path\nargument', 'path\0argument'):
		with pytest.raises(ValueError):win.quoted_path(bad)


def test_registration_only_writes_hkcu_and_notifies_shell(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify registration only writes hkcu and notifies shell.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	writes = []
	class Key:
		def __init__(self, path: str | Path) -> None:
			"""Initialize the key.

			Parameters
			----------
			path : str | Path
				Filesystem path of the file or directory being processed.
			"""
			self.path = path
		def __enter__(self) -> Any:
			"""Return this instance for context-managed resource use.

			Returns
			-------
			object
				This instance for context-managed resource use.
			"""
			return self
		def __exit__(self, *args: Any) -> None:
			"""Release resources when leaving the managed context.

			Parameters
			----------
			*args : tuple, optional
				Additional positional values supplied by the caller.
			"""
			pass
	def create(hive: Any, path: str | Path, reserved: Any, access: Any) -> Any:
		"""Create the test double requested by the enclosing test.

		Parameters
		----------
		hive : object
			Windows registry hive containing the application registration.
		path : str | Path
			Destination path for the generated or saved file.
		reserved : object
			Reserved argument required by the underlying native API.
		access : object
			Access rights requested for the native resource.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		assert hive == 'USER' and access == 2
		return Key(path)
	fake = SimpleNamespace(HKEY_CURRENT_USER='USER', KEY_SET_VALUE=2, REG_NONE=0, REG_SZ=1,
		CreateKeyEx=create, SetValueEx=lambda key, name, reserved, kind, value: writes.append((key.path, name, kind, value)))
	monkeypatch.setitem(sys.modules, 'winreg', fake)
	win.register_application(paths, python)
	assert len(writes) == len(win.registry_entries(paths, python))
	assert any(kind == 0 and value == b'' for _, _, kind, value in writes)


def test_install_copies_same_archive_and_skips_linux_tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify install copies same archive and skips linux tools.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	source = spy_archive(tmp_path)
	checked = [];registered = [];notified = []
	monkeypatch.setattr(inst, 'resolve_python', lambda value: python)
	monkeypatch.setattr(inst, 'check_python', lambda value: checked.append(value))
	monkeypatch.setattr(inst, 'refresh_desktop', lambda *a: (_ for _ in ()).throw(AssertionError('Linux refresh called')))
	monkeypatch.setattr(inst, 'desktop_entry', lambda *a: (_ for _ in ()).throw(AssertionError('Linux launcher called')))
	monkeypatch.setattr(win, 'shortcut_bytes', lambda *a: b'link')
	monkeypatch.setattr(win,'verify_shortcut',lambda *a:None)
	monkeypatch.setattr(win,'notify_shortcut',lambda *a,**kwargs:None)
	monkeypatch.setattr(win, 'register_application', lambda *a: registered.append(a))
	monkeypatch.setattr(win, 'notify_shell', lambda: notified.append(True))
	# fchmod is not available on Windows.
	monkeypatch.delattr(inst.os, 'fchmod', raising=False)
	result = inst.install_application(source, python_executable=str(python))
	assert result.paths == paths and result.python == python and not result.notices
	assert paths.archive.read_bytes() == source.read_bytes() and paths.desktop.read_bytes() == b'link'
	assert checked == [python] and registered == [(paths, python)] and notified == [True]
	stamp = paths.archive.stat().st_mtime_ns
	inst.install_application(paths.archive)
	assert paths.archive.stat().st_mtime_ns == stamp


@pytest.mark.parametrize('failure', ['dependencies', 'shortcut'])
def test_preflight_failure_leaves_existing_installation_untouched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: Any) -> None:
	"""Verify preflight failure leaves existing installation untouched.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	failure : object
		Test case failure supplied to this regression check.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	paths.archive.parent.mkdir(parents=True);paths.archive.write_bytes(b'previous version')
	monkeypatch.setattr(inst, 'resolve_python', lambda value: python)
	def fail(*args: Any) -> None:
		"""Raise the failure required by this regression case.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		"""
		raise OSError('fixture failure')
	monkeypatch.setattr(inst, 'check_python', fail if failure == 'dependencies' else lambda *a: None)
	monkeypatch.setattr(win, 'shortcut_bytes', fail)
	with pytest.raises(OSError, match='fixture failure'):
		inst.install_application(spy_archive(tmp_path), python_executable=str(python))
	assert paths.archive.read_bytes() == b'previous version'
	assert not paths.icon.exists() and not paths.desktop.exists()


def test_registry_failure_reports_usable_installed_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify registry failure reports usable installed files.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	monkeypatch.setattr(inst, 'resolve_python', lambda value: python)
	monkeypatch.setattr(inst, 'check_python', lambda value: None)
	monkeypatch.setattr(win, 'shortcut_bytes', lambda *a: b'link')
	monkeypatch.setattr(win,'verify_shortcut',lambda *a:None)
	monkeypatch.setattr(win,'notify_shortcut',lambda *a,**kwargs:None)
	monkeypatch.setattr(win, 'register_application', lambda *a: (_ for _ in ()).throw(PermissionError('policy')))
	monkeypatch.setattr(win, 'notify_shell', lambda: None)
	result = inst.install_application(spy_archive(tmp_path))
	assert 'registration failed' in result.notices[0] and paths.desktop.exists()


@pytest.mark.parametrize('timeout', [False, True])
def test_shortcut_errors_are_readable_and_do_not_publish(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, timeout: float) -> None:
	"""Verify shortcut errors are readable and do not publish.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	timeout : float
		Maximum wait duration for the operation.
	"""
	paths, python = environment(tmp_path, monkeypatch)
	monkeypatch.setattr(win.shutil, 'which', lambda name: 'powershell.exe')
	def run(command: str, **kwargs: Any) -> Any:
		"""Simulate a subprocess result for the enclosing test.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if timeout:raise subprocess.TimeoutExpired(command, 30)
		return SimpleNamespace(returncode=1, stdout='', stderr='blocked by policy')
	monkeypatch.setattr(win.subprocess, 'run', run)
	with pytest.raises(OSError, match='No installation files were changed') as error:
		win.shortcut_bytes(paths, python)
	assert '-EncodedCommand' not in str(error.value) and not paths.archive.exists()


def test_published_shortcut_is_verified_before_install_reports_success(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify published shortcut is verified before install reports success.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths,python=environment(tmp_path,monkeypatch);source=spy_archive(tmp_path);events=[]
	monkeypatch.setattr(win,'shortcut_bytes',lambda *args:b'link')
	def verify(published: inst.InstallPaths,interpreter: Path) -> None:
		"""Return the verify for the windows installation.

		Parameters
		----------
		published : inst.InstallPaths
			Test case published supplied to this regression check.
		interpreter : Path
			Selected Python interpreter executable.
		"""
		assert published.desktop.read_bytes()==b'link' and published.archive.read_bytes()==source.read_bytes()
		assert interpreter==python;events.append('verify')
	monkeypatch.setattr(win,'verify_shortcut',verify)
	monkeypatch.setattr(win,'notify_shortcut',lambda path,**kwargs:events.append(('shortcut',path,kwargs)))
	monkeypatch.setattr(win,'register_application',lambda *args:events.append('registry'))
	monkeypatch.setattr(win,'notify_shell',lambda:events.append('shell'))
	win.install(paths,python,source)
	assert events==['verify',('shortcut',paths.desktop,{'created':True}),'registry','shell']
	def fail(*args: Any) -> None:
		"""Raise the failure required by this regression case.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		"""
		raise OSError('Installed shortcut cannot be verified')
	monkeypatch.setattr(win,'verify_shortcut',fail);events.clear()
	with pytest.raises(OSError,match='cannot be verified'):win.install(paths,python,source)
	assert not events


def test_final_shortcut_validation_uses_destination_and_reports_failure(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify final shortcut validation uses destination and reports failure.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	paths,python=environment(tmp_path,monkeypatch);paths.desktop.parent.mkdir(parents=True);paths.desktop.write_bytes(b'link');scripts=[]
	monkeypatch.setattr(win.shutil,'which',lambda name:'powershell.exe')
	def run(command: list[str],**kwargs: Any) -> Any:
		"""Simulate a subprocess result for the enclosing test.

		Parameters
		----------
		command : list[str]
			Command name, callback or source command to process.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		scripts.append(base64.b64decode(command[-1]).decode('utf-16-le'))
		return SimpleNamespace(returncode=1,stderr='Shortcut application identity is missing',stdout='')
	monkeypatch.setattr(win.subprocess,'run',run)
	with pytest.raises(OSError,match='could not be verified') as error:win.verify_shortcut(paths,python)
	assert str(paths.desktop) in str(error.value)
	assert '$path='+win.powershell_literal(paths.desktop) in scripts[0]
	assert 'CreateShortcut($path)' in scripts[0] and win.APP_ID in scripts[0]
	paths.desktop.unlink()
	with pytest.raises(OSError,match='is missing'):win.verify_shortcut(paths,python)
	assert len(scripts)==1


def test_start_menu_notification_includes_link_and_programs_folder(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify start menu notification includes link and programs folder.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import ctypes
	calls=[]
	class Function:
		def __call__(self,event: int,flags: int,item: Any,other: Any) -> None:
			"""Provide the controlled call behavior required by this test.

			Parameters
			----------
			event : int
				Event that triggered this handler; omitted for a direct call.
			flags : int
				Flags controlling the underlying API or pattern matching.
			item : object
				Individual value or widget item being processed.
			other : object
				Test case other supplied to this regression check.
			"""
			calls.append((event,flags,ctypes.wstring_at(item),other))
	monkeypatch.setattr(ctypes,'WinDLL',lambda *args,**kwargs:SimpleNamespace(SHChangeNotify=Function()),raising=False)
	path=tmp_path/'Programs/TyX.lnk';win.notify_shortcut(path)
	assert calls==[(0x2000,0x1005,str(path),None),(0x1000,0x1005,str(path.parent),None)]
	calls.clear();win.notify_shortcut(path,created=True)
	assert calls[0][0]==0x2
	calls.clear();win.notify_shortcut(path,removed=True)
	assert calls[0][0]==0x4


@pytest.mark.skipif(sys.platform!='win32',reason='Requires native Windows Shell and PowerShell')
def test_native_shortcut_identity_and_target_roundtrip(tmp_path: Path) -> None:
	"""Verify native shortcut identity and target roundtrip.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	paths=inst.InstallPaths(tmp_path/'TyX/tyx.pyz',tmp_path/'Programs/TyX.lnk',tmp_path/'TyX/tyx.ico',None,'win32')
	paths.archive.parent.mkdir();paths.archive.write_bytes(b'test archive')
	paths.icon.write_bytes(win.icon_bytes());paths.desktop.parent.mkdir()
	paths.desktop.write_bytes(win.shortcut_bytes(paths,Path(sys.executable)))
	win.verify_shortcut(paths,Path(sys.executable))


def test_process_identity_matches_shortcut_and_failure_is_detected(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify process identity matches shortcut and failure is detected.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import ctypes
	from tyx.platform.application_identity import set_windows_app_id
	calls=[]
	class Function:
		def __call__(self,identity: str) -> int:
			"""Provide the controlled call behavior required by this test.

			Parameters
			----------
			identity : str
				Test case identity supplied to this regression check.

			Returns
			-------
			int
				Fixture or simulated result consumed by the test.
			"""
			calls.append(identity);return 0
	function=Function()
	monkeypatch.setattr(ctypes,'WinDLL',lambda *args,**kwargs:SimpleNamespace(SetCurrentProcessExplicitAppUserModelID=function),raising=False)
	set_windows_app_id();assert calls==[win.APP_ID]
	class Failure:
		def __call__(self,identity: str) -> int:
			"""Provide the controlled call behavior required by this test.

			Parameters
			----------
			identity : str
				Test case identity supplied to this regression check.

			Returns
			-------
			int
				Fixture or simulated result consumed by the test.
			"""
			return -1
	monkeypatch.setattr(ctypes,'WinDLL',lambda *args,**kwargs:SimpleNamespace(SetCurrentProcessExplicitAppUserModelID=Failure()))
	with pytest.raises(OSError,match='identity failed'):set_windows_app_id()
