"""User-only Windows shortcut and file-handler registration; no Linux imports."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.platform.installation import InstallPaths
	import pathlib
	import tyx.platform.installation


import base64
from importlib.resources import files
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from tyx.platform.application_identity import APP_ID
from tyx.platform.windows_shortcut import PROPERTY_STORE_SCRIPT

PROG_ID = 'TyX.Document'
CAPABILITIES = r'Software\TyX\Capabilities'


def user_folder(csidl: int, fallback: Path) -> Path:
	"""Honor redirected Windows user folders without invoking a shell.

	Parameters
	----------
	csidl : int
		Windows shell-folder identifier passed to ``SHGetFolderPathW``.
	fallback : pathlib.Path
		Fallback folder when the shell lookup is unavailable or fails.

	Returns
	-------
	pathlib.Path
		Shell folder path, or the supplied fallback.
	"""
	import ctypes
	from ctypes import wintypes
	buffer = ctypes.create_unicode_buffer(32768)
	function = ctypes.WinDLL('shell32', use_last_error=True).SHGetFolderPathW
	function.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR]
	function.restype = ctypes.c_long
	if function(None, csidl, None, 0, buffer) == 0 and buffer.value:
		return Path(buffer.value)
	return fallback


def install_paths() -> tyx.platform.installation.InstallPaths:
	"""Install the paths.

	Returns
	-------
	tyx.platform.installation.InstallPaths
		Resolved filesystem location produced by the operation.
	"""
	from tyx.platform.installation import InstallPaths
	home = Path.home()
	local = user_folder(0x1c, Path(os.environ.get('LOCALAPPDATA', home / 'AppData' / 'Local')))
	programs = user_folder(0x02, Path(os.environ.get('APPDATA', home / 'AppData' / 'Roaming')) / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs')
	application = local / 'TyX'
	return InstallPaths(application / 'tyx.pyz', programs / 'TyX.lnk',
		application / 'tyx.ico', None, 'win32')


def console_python(python: Path) -> Path:
	"""Use pythonw's console sibling for a probe that returns JSON on stdout.

	Parameters
	----------
	python : pathlib.Path
		Selected Python interpreter executable.

	Returns
	-------
	pathlib.Path
		Console interpreter used for subprocess probes.
	"""
	python = Path(python)
	if python.name.lower() == 'pythonw.exe':
		console = python.with_name('python.exe')
		if not console.is_file():
			raise OSError('Select python.exe from the same environment; pythonw.exe has no console sibling for the dependency check.')
		return console
	return python


def gui_python(python: Path) -> Path:
	"""Prefer the chosen environment's pythonw for a console-free GUI launch.

	Parameters
	----------
	python : pathlib.Path
		Selected Python interpreter executable.

	Returns
	-------
	pathlib.Path
		Windowed interpreter when its sibling executable exists.
	"""
	python = Path(python)
	if python.name.lower() == 'python.exe':
		windowed = python.with_name('pythonw.exe')
		if windowed.is_file():return windowed
	return python


def quoted_path(path: str | Path) -> str:
	"""Quote a Windows executable or filename for ShellExecute, not cmd.exe.

	Parameters
	----------
	path : str or pathlib.Path
		Executable or filename quoted for Windows ShellExecute.

	Returns
	-------
	str
		ShellExecute-compatible quoted path.
	"""
	value = str(path)
	if '"' in value or any(ord(char) < 32 or ord(char) == 127 for char in value):
		raise ValueError('Installation paths must not contain quotes or control characters.')
	return '"' + value + '"'


def powershell_literal(value: pathlib.Path|str) -> str:
	"""Return the powershell literal for the windows installation.

	Parameters
	----------
	value : pathlib.Path | str
		Value to validate, assign or convert.

	Returns
	-------
	str
		The powershell literal for the windows installation.
	"""
	return "'" + str(value).replace("'", "''") + "'"


def shortcut_bytes(paths: InstallPaths, python: Path) -> bytes:
	"""Ask Windows Script Host for a native .lnk, staged before publication.

	Parameters
	----------
	paths : InstallPaths
		Resolved per-user archive, launcher, icon and association paths.
	python : pathlib.Path
		Selected Python interpreter executable.

	Returns
	-------
	bytes
		Native Windows shortcut file contents.
	"""
	with tempfile.TemporaryDirectory(prefix='tyx-install-') as directory:
		shortcut = Path(directory) / 'TyX.lnk'
		arguments = quoted_path(paths.archive) + ' --'
		script = "$ErrorActionPreference='Stop'\n$shell=New-Object -ComObject WScript.Shell\n"
		script += '$link=$shell.CreateShortcut(' + powershell_literal(shortcut) + ')\n'
		for name, value in (('TargetPath', gui_python(python)), ('Arguments', arguments),
			('WorkingDirectory', paths.archive.parent), ('IconLocation', str(paths.icon) + ',0'),
			('Description', 'Write and edit Typst documents')):
			script += '$link.' + name + '=' + powershell_literal(value) + '\n'
		script += '$link.Save()\n' + PROPERTY_STORE_SCRIPT
		script += '[TyXShortcutIdentity]::Set('+powershell_literal(shortcut)+','+powershell_literal(APP_ID)+')\n'
		script += shortcut_check_script(shortcut,paths,python)
		powershell(script,'Could not create the Start-menu shortcut. No installation files were changed.')
		if not shortcut.is_file() or not shortcut.stat().st_size:
			raise OSError('Could not create the Start-menu shortcut. No installation files were changed.')
		return shortcut.read_bytes()


def powershell(script: str, failure: str) -> None:
	"""Run a checked PowerShell script without opening a console window.

	Parameters
	----------
	script : str
		Script used by this operation.
	failure : str
		Failure used by this operation.
	"""
	system=Path(os.environ.get('SystemRoot',r'C:\Windows'))
	program: str | Path=system/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
	if not program.is_file():program=shutil.which('powershell.exe') or shutil.which('pwsh.exe') or ''
	if not program:raise OSError(failure+' Windows PowerShell is unavailable.')
	encoded=base64.b64encode(script.encode('utf-16-le')).decode('ascii')
	try:
		result=subprocess.run([str(program),'-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',encoded],
			stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',errors='replace',
			timeout=30,check=False,shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
	except (OSError,subprocess.TimeoutExpired) as error:
		message='PowerShell timed out' if isinstance(error,subprocess.TimeoutExpired) else str(error)
		raise OSError(failure+' '+message) from None
	if result.returncode:raise OSError(failure+' '+(result.stderr.strip() or f'exit status {result.returncode}'))


def shortcut_check_script(shortcut: Path, paths: InstallPaths, python: Path) -> str:
	"""Return the shortcut check script for the windows installation.

	Parameters
	----------
	shortcut : Path
		Shortcut used by this operation.
	paths : InstallPaths
		Resolved file locations used by the operation.
	python : Path
		Selected Python interpreter executable.

	Returns
	-------
	str
		The shortcut check script for the windows installation.
	"""
	return (
		'$path='+powershell_literal(shortcut)+'\n'
		"if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw 'Shortcut is missing' }\n"
		"$check=(New-Object -ComObject WScript.Shell).CreateShortcut($path)\n"
		"if (![string]::Equals($check.TargetPath,"+powershell_literal(gui_python(python))+",[StringComparison]::OrdinalIgnoreCase)) { throw 'Shortcut target does not match the selected Python' }\n"
		"if ($check.Arguments -cne "+powershell_literal(quoted_path(paths.archive)+' --')+") { throw 'Shortcut arguments do not match the installed TyX archive' }\n"
		'$folder=(New-Object -ComObject Shell.Application).NameSpace('+powershell_literal(shortcut.parent)+')\n'
		'$item=$folder.ParseName('+powershell_literal(shortcut.name)+')\n'
		"if ($item.ExtendedProperty('System.AppUserModel.ID') -cne "+powershell_literal(APP_ID)+") { throw 'Shortcut application identity is missing or incorrect' }\n"
	)


def verify_shortcut(paths: InstallPaths, python: Path) -> None:
	"""Verify the installed shortcut target, arguments and application ID.

	Parameters
	----------
	paths : InstallPaths
		Resolved file locations used by the operation.
	python : Path
		Selected Python interpreter executable.
	"""
	if not paths.desktop.is_file():raise OSError('Installed Start-menu shortcut is missing: '+str(paths.desktop))
	powershell("$ErrorActionPreference='Stop'\n"+shortcut_check_script(paths.desktop,paths,python),
		'Installation files were copied, but the Start-menu shortcut could not be verified: '+str(paths.desktop)+'.')


def notify_shortcut(path: Path, *, removed: bool=False, created: bool=False) -> None:
	"""Notify the shortcut.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	removed : bool, optional
		Whether the associated resource has been removed.
	created : bool, optional
		Whether the associated resource has just been created.
	"""
	import ctypes
	from ctypes import wintypes
	function=ctypes.WinDLL('shell32',use_last_error=True).SHChangeNotify
	function.argtypes=[ctypes.c_long,wintypes.UINT,ctypes.c_void_p,ctypes.c_void_p];function.restype=None
	for event,item in ((0x4 if removed else 0x2 if created else 0x2000,path),(0x1000,path.parent)):
		buffer=ctypes.create_unicode_buffer(str(item))
		function(event,0x1005,ctypes.cast(buffer,ctypes.c_void_p),None)  # SHCNF_PATHW | SHCNF_FLUSH



def icon_bytes() -> bytes:
	"""Return the icon bytes for the windows installation.

	Returns
	-------
	bytes
		The icon bytes for the windows installation.
	"""
	from PIL import Image
	with Image.open(BytesIO(files('tyx').joinpath('assets/tyx-128.png').read_bytes())) as image:
		buffer = BytesIO()
		image.convert('RGBA').resize((256, 256), Image.Resampling.LANCZOS).save(buffer, format='ICO', sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
	return buffer.getvalue()


def registry_entries(paths: InstallPaths, python: Path) -> list[tuple[str, str, str]]:
	"""Describe the document handler and project association; never UserChoice.

	Parameters
	----------
	paths : InstallPaths
		Resolved per-user archive, launcher, icon and association paths.
	python : pathlib.Path
		Selected Python interpreter executable.

	Returns
	-------
	list of (str, str, str)
		Registry key, value name and string payload triples for this
		application.
	"""
	from tyx.platform.installation import PROJECT_MIME
	classes = r'Software\Classes'
	program = classes + '\\' + PROG_ID
	command = quoted_path(gui_python(python)) + ' ' + quoted_path(paths.archive) + ' -- "%1"'
	icon = quoted_path(paths.icon) + ',0'
	return [
		(program, '', 'Typst document'),
		(program, 'FriendlyTypeName', 'Typst document'),
		(program, 'AppUserModelID', APP_ID),
		(program + r'\Application', 'ApplicationName', 'TyX'),
		(program + r'\Application', 'ApplicationDescription', 'Write and edit Typst documents'),
		(program + r'\Application', 'ApplicationIcon', icon),
		(program + r'\DefaultIcon', '', icon),
		(program + r'\shell\open', 'FriendlyAppName', 'TyX'),
		(program + r'\shell\open\command', '', command),
		(classes + r'\.typ\OpenWithProgids', PROG_ID, None),
		(classes + r'\.typz', '', PROG_ID),
		(classes + r'\.typz', 'Content Type', PROJECT_MIME),
		(classes + r'\.typz\OpenWithProgids', PROG_ID, None),
		(classes + r'\MIME\Database\Content Type'+'\\'+PROJECT_MIME, 'Extension', '.typz'),
		(CAPABILITIES, 'ApplicationName', 'TyX'),
		(CAPABILITIES, 'ApplicationDescription', 'Write and edit Typst documents'),
		(CAPABILITIES, 'ApplicationIcon', icon),
		(CAPABILITIES + r'\FileAssociations', '.typ', PROG_ID),
		(CAPABILITIES + r'\FileAssociations', '.typz', PROG_ID),
		(CAPABILITIES + r'\MimeAssociations', PROJECT_MIME, PROG_ID),
		(r'Software\RegisteredApplications', 'TyX', CAPABILITIES),
	]


def register_application(paths: tyx.platform.installation.InstallPaths, python: pathlib.Path) -> None:
	"""Register the application.

	Parameters
	----------
	paths : tyx.platform.installation.InstallPaths
		Resolved file locations used by the operation.
	python : pathlib.Path
		Selected Python interpreter executable.
	"""
	import winreg
	for path, name, value in registry_entries(paths, python):
		with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
			winreg.SetValueEx(key, name, 0, winreg.REG_NONE if value is None else winreg.REG_SZ, b'' if value is None else value)


def notify_shell() -> None:
	"""Notify the shell."""
	import ctypes
	from ctypes import wintypes
	function = ctypes.WinDLL('shell32', use_last_error=True).SHChangeNotify
	function.argtypes = [ctypes.c_long, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p]
	function.restype = None
	function(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED / SHCNF_IDLIST


def install(paths: tyx.platform.installation.InstallPaths, python: pathlib.Path, source: pathlib.Path) -> tyx.platform.installation.InstallResult:
	"""Install the windows installation.

	Parameters
	----------
	paths : tyx.platform.installation.InstallPaths
		Resolved file locations used by the operation.
	python : pathlib.Path
		Selected Python interpreter executable.
	source : pathlib.Path
		Source text or source resource consumed by the operation.

	Returns
	-------
	tyx.platform.installation.InstallResult
		Value produced by the requested operation.
	"""
	from tyx.platform.installation import archive_bytes, write_installation, InstallResult
	# Validate/generate everything first, including the native shortcut. Repeated
	# installs update stable paths and never depend on the downloaded archive.
	payloads = [(paths.archive, archive_bytes(source)), (paths.icon, icon_bytes()),
		(paths.desktop, shortcut_bytes(paths, python))]
	existed=paths.desktop.exists()
	write_installation(payloads)
	verify_shortcut(paths,python)
	notices = []
	try:notify_shortcut(paths.desktop,created=not existed)
	except OSError as error:notices.append('Windows Start-menu refresh failed: '+str(error))
	try:register_application(paths, python)
	except OSError as error:notices.append('Windows file-association registration failed: ' + str(error))
	try:notify_shell()
	except OSError as error:notices.append('Windows shell refresh failed: ' + str(error))
	return InstallResult(paths, python, tuple(notices))


def registration_work(paths: InstallPaths, python: Path) -> list[tuple[str,str,str]]:
	"""Return the registration work for the windows installation.

	Parameters
	----------
	paths : InstallPaths
		Resolved file locations used by the operation.
	python : Path
		Selected Python interpreter executable.

	Returns
	-------
	list[tuple[str, str, str]]
		The registration work for the windows installation.
	"""
	import winreg
	result=[]
	for path,name,value in registry_entries(paths,python):
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as key:current=winreg.QueryValueEx(key,name)[0]
			action='Unchanged' if current==(b'' if value is None else value) else 'Replace'
		except FileNotFoundError:action='Create'
		result.append(('HKCU\\'+path+' → '+(name or '(Default)'),action,'Per-user file-handler registration.'))
	return result


def removal_registry() -> list[tuple[str,str,object]]:
	"""Return the removal registry for the windows installation.

	Returns
	-------
	list[tuple[str, str, object]]
		The removal registry for the windows installation.
	"""
	import winreg
	result=[]
	def collect(path: str) -> None:
		"""Collect the removal registry.

		Parameters
		----------
		path : str
			Filesystem path of the file or directory being processed.
		"""
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as key:
				index=0
				while True:
					try:name,value,_=winreg.EnumValue(key,index)
					except OSError:break
					result.append((path,name,value));index+=1
				index=0;children=[]
				while True:
					try:children.append(winreg.EnumKey(key,index));index+=1
					except OSError:break
			for child in children:collect(path+'\\'+child)
		except FileNotFoundError:pass
	collect(r'Software\Classes'+'\\'+PROG_ID);collect(CAPABILITIES)
	for path,name,expected in ((r'Software\Classes\.typ\OpenWithProgids',PROG_ID,None),(r'Software\Classes\.typz\OpenWithProgids',PROG_ID,None),(r'Software\Classes\.typz','',PROG_ID),(r'Software\RegisteredApplications','TyX',CAPABILITIES)):
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as key:value=winreg.QueryValueEx(key,name)[0]
			if expected is None or value==expected:result.append((path,name,value))
		except FileNotFoundError:pass
	return result


def unregister_application(entries: tuple[tuple[str,str,object],...]) -> tuple[str,...]:
	"""Unregister the application.

	Parameters
	----------
	entries : tuple[tuple[str, str, object], ...]
		Entries used by this operation.

	Returns
	-------
	tuple[str, ...]
		Collected values in the order and structure defined by this
		operation.
	"""
	import winreg
	notices=[]
	for path,name,expected in entries:
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE) as key:
				if winreg.QueryValueEx(key,name)[0]!=expected:
					notices.append('Kept a registry value changed after review: '+path);continue
				winreg.DeleteValue(key,name)
		except FileNotFoundError:pass
		except OSError as error:notices.append(f'{path}: {error}')
	prune={path for path,_,_ in entries}
	if any(path.startswith(CAPABILITIES) for path,_,_ in entries):prune.add(CAPABILITIES.rpartition('\\')[0])
	for path,_,_ in entries:
		for owner in (r'Software\Classes'+'\\'+PROG_ID,CAPABILITIES):
			parent=path.rpartition('\\')[0]
			while parent==owner or parent.startswith(owner+'\\'):
				prune.add(parent);parent=parent.rpartition('\\')[0]
	for path in sorted(prune,key=len,reverse=True):
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as key:
				children,values,_=winreg.QueryInfoKey(key)
			if not children and not values:winreg.DeleteKey(winreg.HKEY_CURRENT_USER,path)
		except OSError:pass
	return tuple(notices)
