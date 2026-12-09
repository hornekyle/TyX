"""Per-user installation with platform-specific desktop integration."""
from __future__ import annotations
from typing import Sequence, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.platform.maintenance import MaintenancePlan
	import pathlib


from dataclasses import dataclass
from importlib.resources import files
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from tyx.platform.native_window import APP_ID
from tyx.platform.dependencies import PythonReport

MIME='text/vnd.typst'
PROJECT_MIME='application/x-typesetter'
ICON='tyx'
ENTRY_POINT='import runpy\nif __name__ == "__main__":\n\trunpy.run_module("tyx", run_name="__main__", alter_sys=True)\n'
MIME_XML=b'''<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="text/vnd.typst">
    <comment>Typst document</comment>
    <alias type="text/x-typst"/>
    <sub-class-of type="text/plain"/>
    <glob pattern="*.typ"/>
    <icon name="tyx"/>
  </mime-type>
  <mime-type type="application/x-typesetter">
    <comment>Typst project archive</comment>
    <sub-class-of type="application/zip"/>
    <glob pattern="*.typz"/>
    <icon name="tyx"/>
  </mime-type>
</mime-info>
'''


@dataclass(frozen=True)
class InstallPaths:
	archive: Path
	desktop: Path
	icon: Path
	mime: Path | None
	platform: str = 'linux'


@dataclass(frozen=True)
class InstallResult:
	paths: InstallPaths
	python: Path
	notices: tuple[str,...] = ()


def install_paths() -> InstallPaths:
	"""Keep application bytes in .local and honor the user's XDG data directory.

	Returns
	-------
	InstallPaths
		Per-user archive, launcher, icon and MIME/association destinations.
	"""
	if sys.platform=='win32':
		from tyx.platform.windows_installation import install_paths as windows_paths
		return windows_paths()
	if sys.platform!='linux':raise OSError('Application-menu installation is available on Linux and Windows only.')
	home=Path.home();local=home/'.local'/'share'
	value=os.environ.get('XDG_DATA_HOME','');data=Path(value) if value and Path(value).is_absolute() else local
	return InstallPaths(local/'tyx'/'tyx.pyz',
		data/'applications'/(APP_ID+'.desktop'),data/'icons'/'hicolor'/'128x128'/'apps'/(ICON+'.png'),
		data/'mime'/'packages'/(APP_ID+'.xml'))


def system_python() -> Path:
	"""Use the distribution's Python, independent of a virtualenv or user PATH.

	Returns
	-------
	pathlib.Path
		Selected distribution or system Python executable.
	"""
	if sys.platform=='win32':return Path(sys.executable)
	for name in ('/usr/bin/python3','/bin/python3'):
		path=Path(name)
		if path.is_file() and os.access(path,os.X_OK):return path
	value=shutil.which('python3',path=os.defpath)
	if value:return Path(value)
	raise OSError('System Python 3 was not found. Install Python 3.10 or later with Tkinter, Pillow, the Python typst package and PyMuPDF.')


def resolve_python(value: str='') -> Path:
	"""Select a Python executable, retaining virtual-environment symlink paths.

	Parameters
	----------
	value : str, optional
		Input value to decode or validate. Defaults to ``''``.

	Returns
	-------
	pathlib.Path
		Absolute interpreter path, retaining virtual-environment symlinks.
	"""
	if value is None:value=''
	try:value=os.fspath(value)
	except TypeError:raise ValueError('Python executable must be a path or left blank.') from None
	if not isinstance(value,str):raise ValueError('Python executable must be a path or left blank.')
	value=value.strip()
	if len(value)>=2 and value[0]==value[-1]=='"':value=value[1:-1]
	if any(ord(char)<32 or ord(char)==127 for char in value):raise ValueError('Python executable must be a single path without control characters.')
	if not value:return system_python()
	candidate=os.path.expandvars(os.path.expanduser(value))
	path=shutil.which(candidate)
	if path is None:raise OSError(f'Python executable not found or not executable: {candidate}')
	# Resolving symlinks here would turn venv/bin/python into the base Python
	# and discard the environment's associated packages.
	return Path(os.path.abspath(path))


def check_python(python: Path) -> PythonReport:
	"""Check the python.

	Parameters
	----------
	python : Path
		Selected Python interpreter executable.

	Returns
	-------
	PythonReport
		Value produced by the requested operation.
	"""
	from tyx.platform.dependencies import scan_python
	return scan_python(python,windows=sys.platform=='win32')


def desktop_argument(value: str) -> str:
	"""Quote one Exec argument using desktop-entry rules, never shell quoting.

	Parameters
	----------
	value : str
		Input value to decode or validate.

	Returns
	-------
	str
		Quoted desktop-entry Exec argument.
	"""
	value=str(value)
	if any(ord(char)<32 or ord(char)==127 for char in value):raise ValueError('Installation paths must not contain control characters.')
	quoted='"'+''.join('\\'+char if char in '\\"`$' else char for char in value.replace('%','%%'))+'"'
	return quoted.replace('\\','\\\\')


def desktop_entry(paths: InstallPaths,python: pathlib.Path) -> bytes:
	"""Return the desktop entry for the installation.

	Parameters
	----------
	paths : InstallPaths
		Resolved file locations used by the operation.
	python : pathlib.Path
		Selected Python interpreter executable.

	Returns
	-------
	bytes
		The desktop entry for the installation.
	"""
	program=[python]
	# Some launchers validate the unexpanded first token, so literal %% in an
	# executable path is rejected even though it is valid in argument paths.
	# '=' is also reserved in the executable token by the desktop-entry spec.
	# env execs the exact absolute Python path without resolving venv symlinks.
	if any(char in str(python) for char in '%='):
		env=shutil.which('env',path=os.defpath)
		if not env:raise OSError('The env utility is required for this Python executable path.')
		program=[Path(env),python]
	command=' '.join(desktop_argument(value) for value in (*program,paths.archive))+' -- %F'
	return ('[Desktop Entry]\nType=Application\nVersion=1.0\nName=TyX\n'
		'GenericName=Typst Document Editor\nComment=Write and edit Typst documents\n'
		f'Exec={command}\nIcon={ICON}\nTerminal=false\nCategories=Office;WordProcessor;\n'
		f'MimeType={MIME};text/x-typst;{PROJECT_MIME};\nStartupWMClass=TyX\nStartupNotify=false\n'
		'Keywords=Typst;Writing;Documents;Equations;\n').encode('utf-8')


def archive_bytes(source: str | Path | None=None) -> bytes:
	"""Copy a running zipapp exactly, or package an extracted application.

	Parameters
	----------
	source : str or pathlib.Path, optional
		Existing zipapp to copy; omitted values package the running
		application.

	Returns
	-------
	bytes
		Exact running archive bytes or a new package of the extracted
		source.
	"""
	if source is None:
		loader=getattr(sys.modules[__package__],'__loader__',None)
		archive=getattr(loader,'archive',None)
		source=Path(archive) if archive else Path(__file__).resolve().parents[1]
	source=Path(source)
	if source.is_file():
		data=source.read_bytes()
		try:
			with zipfile.ZipFile(BytesIO(data)) as archive:
				if '__main__.py' not in archive.namelist() or not {'tyx/ui/app.py', 'tyx/app.py'}.intersection(archive.namelist()): raise ValueError('Not a TyX archive.')
		except zipfile.BadZipFile:raise ValueError('The running TyX archive could not be read.') from None
		return data
	if not ((source/'ui/app.py').is_file() or (source/'app.py').is_file()) or not (source/'__init__.py').is_file():raise ValueError('Could not find the TyX package to install.')
	buffer=BytesIO()
	with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED) as archive:
		archive.writestr('__main__.py',ENTRY_POINT)
		for path in sorted(source.rglob('*')):
			if not path.is_file() or path.is_symlink():continue
			relative=path.relative_to(source)
			if any(part.startswith('.') or part=='__pycache__' for part in relative.parts):continue
			if path.name == 'py.typed' or path.suffix in ('.py','.png','.json','.md'):archive.write(path,'tyx/'+relative.as_posix())
	return buffer.getvalue()


def icon_bytes() -> bytes:
	"""Return the icon bytes for the installation.

	Returns
	-------
	bytes
		The icon bytes for the installation.
	"""
	from PIL import Image
	with Image.open(BytesIO(files('tyx').joinpath('assets/tyx-128.png').read_bytes())) as image:
		buffer=BytesIO();image.convert('RGBA').resize((128,128),Image.Resampling.LANCZOS).save(buffer,format='PNG')
	return buffer.getvalue()


def write_installation(payloads: Sequence[tuple[Path, bytes]]) -> None:
	"""Stage files before replacement; publish associations after the launcher.

	Parameters
	----------
	payloads : sequence of (pathlib.Path, bytes)
		Installation destinations and exact file payloads in publication
		order.
	"""
	staged=[]
	try:
		for target,data in payloads:
			target.parent.mkdir(parents=True,exist_ok=True)
			if target.is_file() and not target.is_symlink() and target.read_bytes()==data:continue
			fd,name=tempfile.mkstemp(prefix='.'+target.name+'-',dir=target.parent)
			staged.append((Path(name),target))
			with os.fdopen(fd,'wb') as output:
				output.write(data);output.flush();os.fsync(output.fileno())
				if hasattr(os,'fchmod'):os.fchmod(output.fileno(),0o644)
		for temporary,target in staged:os.replace(temporary,target)
	finally:
		for temporary,_ in staged:temporary.unlink(missing_ok=True)


def refresh_desktop(paths: InstallPaths) -> tuple[str, ...]:
	"""Refresh user MIME/application caches; report missing/failing utilities.

	Parameters
	----------
	paths : InstallPaths
		Resolved per-user archive, launcher, icon and association paths.

	Returns
	-------
	tuple of str
		Notices for unavailable or unsuccessful desktop cache refresh
		tools.
	"""
	notices=[]
	commands=[('update-mime-database',[str(paths.mime.parent.parent)],True),('update-desktop-database',[str(paths.desktop.parent)],True)]
	kde=shutil.which('kbuildsycoca6') or shutil.which('kbuildsycoca5')
	if kde:commands.append((kde,[],False))
	for program,args,required in commands:
		executable=program if Path(program).is_absolute() else shutil.which(program)
		if not executable:
			if required:notices.append(f'{program} is unavailable. Install the desktop MIME/application utilities and run Install again to refresh file associations.')
			continue
		try:
			result=subprocess.run([executable,*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=20,check=False,shell=False)
			if result.returncode:notices.append(f'{Path(program).name} failed: '+(result.stderr.strip() or f'exit status {result.returncode}'))
		except (OSError,subprocess.TimeoutExpired) as error:notices.append(f'{Path(program).name}: {error}')
	return tuple(notices)


def install_application(source: str | Path | None=None,*,python_executable: str='', plan: MaintenancePlan | None=None) -> InstallResult:
	"""Install for this user and configure project archives to open in TyX.

	Parameters
	----------
	source : str or pathlib.Path, optional
		Archive to install; omitted values use the running application.
	python_executable : str, optional
		Requested Python executable; an empty string selects the system
		interpreter. Defaults to ``''``.
	plan : MaintenancePlan, optional
		Reviewed file and package inventory captured before confirmation.

	Returns
	-------
	InstallResult
		Installed paths, selected interpreter and non-fatal refresh
		notices.
	"""
	if plan is not None:
		if plan.operation!='install':raise ValueError('Expected an installation plan.')
		from tyx.platform.maintenance import validate_plan
		validate_plan(plan);paths=plan.paths;python=plan.python;report=plan.report
	else:
		paths=install_paths();python=resolve_python(python_executable);report=check_python(python)
	warnings=report.warnings if report is not None else ()
	if paths.platform=='win32':
		from tyx.platform.windows_installation import install
		result=install(paths,python,source)
		return InstallResult(paths,python,tuple(warnings)+result.notices)
	# Build and validate all payloads before touching an existing installation.
	payloads=[(paths.archive,archive_bytes(source)),(paths.icon,icon_bytes()),(paths.mime,MIME_XML),(paths.desktop,desktop_entry(paths,python))]
	from tyx.platform.file_associations import default_payloads
	payloads.extend(default_payloads(PROJECT_MIME,paths.desktop.name))
	write_installation(payloads)
	return InstallResult(paths,python,tuple(warnings)+refresh_desktop(paths))
