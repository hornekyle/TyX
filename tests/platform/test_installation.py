"""User-only installation, desktop quoting, MIME discovery and safe updates."""
from __future__ import annotations
from typing import Any


import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
import zipfile
import pytest
from tyx.platform import installation as inst


def user_environment(tmp_path: Path,monkeypatch: pytest.MonkeyPatch,unusual: bool=False) -> Any:
	"""Configure an isolated user installation environment.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	unusual : bool, optional
		Whether to enable unusual for this operation.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	home=tmp_path/('Home Δ spaces %F $quote" slash\\' if unusual else 'Home')
	home.mkdir();data=home/'Desktop data'
	monkeypatch.setenv('HOME',str(home));monkeypatch.setenv('XDG_DATA_HOME',str(data))
	monkeypatch.setenv('XDG_CONFIG_HOME',str(home/'config'));monkeypatch.setenv('XDG_CACHE_HOME',str(home/'cache'))
	monkeypatch.delenv('DBUS_SESSION_BUS_ADDRESS',raising=False)
	return home,data


def spy_archive(tmp_path: Path) -> Any:
	"""Create a archive test fixture.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	path=tmp_path/'download.pyz'
	with zipfile.ZipFile(path,'w') as z:
		z.writestr('__main__.py','import sys,os,json\nfrom pathlib import Path\nPath(os.environ["TYPST_INSTALL_LAUNCH_LOG"]).write_text(json.dumps(sys.argv),encoding="utf-8")\n')
		z.writestr('tyx/app.py','# archive fixture\n')
	return path


def test_install_paths_honor_xdg_metadata_but_keep_archive_in_local(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify install paths honor xdg metadata but keep archive in local.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	home,data=user_environment(tmp_path,monkeypatch)
	paths=inst.install_paths()
	assert paths.archive==home/'.local/share/tyx/tyx.pyz'
	assert paths.desktop==data/'applications'/f'{inst.APP_ID}.desktop'
	monkeypatch.setenv('XDG_DATA_HOME','relative/path')
	assert inst.install_paths().desktop.parent==home/'.local/share/applications'
	monkeypatch.setenv('PATH','/not-a-python-location');monkeypatch.setenv('VIRTUAL_ENV','/fake-venv')
	assert str(inst.system_python()) in ('/usr/bin/python3','/bin/python3')
	monkeypatch.setattr(inst.sys,'platform','darwin')
	with pytest.raises(OSError,match='Linux and Windows only'):inst.install_paths()


def test_installation_copies_archive_exactly_and_preserves_default_associations(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify installation copies archive exactly.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	home,data=user_environment(tmp_path,monkeypatch);source=spy_archive(tmp_path)
	defaults=home/'config/mimeapps.list';defaults.parent.mkdir();defaults.write_text('[Default Applications]\ntext/vnd.typst=other.desktop;\n')
	monkeypatch.setattr(inst,'check_python',lambda python:None)
	monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	result=inst.install_application(source)
	assert result.paths.archive.read_bytes()==source.read_bytes()
	assert 'Categories=Office;WordProcessor;' in result.paths.desktop.read_text()
	assert 'MimeType=text/vnd.typst;text/x-typst;' in result.paths.desktop.read_text()
	assert 'StartupWMClass=TyX' in result.paths.desktop.read_text()
	assert str(result.python) in result.paths.desktop.read_text()
	assert '%F' in result.paths.desktop.read_text()
	assert 'text/vnd.typst=other.desktop;\n' in defaults.read_text()
	assert inst.PROJECT_MIME+'='+result.paths.desktop.name+';' in defaults.read_text()
	stamp=result.paths.archive.stat().st_mtime_ns
	inst.install_application(source)
	assert result.paths.archive.stat().st_mtime_ns==stamp
	# Reinstalling from the installed archive is safe and retains identical bytes.
	inst.install_application(result.paths.archive)
	assert result.paths.archive.read_bytes()==source.read_bytes()


def test_dependency_warnings_do_not_block_installation(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify dependency warnings do not block installation.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.platform.dependencies import PACKAGES
	user_environment(tmp_path,monkeypatch)
	packages=[[item[0],'Missing/unavailable' if item[0]=='typst' else 'Detected','10','not installed' if item[0]=='typst' else ''] for item in PACKAGES]
	for response in (SimpleNamespace(returncode=0,stdout=json.dumps({'version':[3,13,0],'executable':'python','packages':packages}),stderr=''),
		SimpleNamespace(returncode=0,stdout=json.dumps({'version':[3,8,0],'executable':'python','packages':packages}),stderr=''),
		SimpleNamespace(returncode=1,stdout='',stderr='broken system Python')):
		monkeypatch.setattr(inst.subprocess,'run',lambda *a,**kw:response)
		monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
		result=inst.install_application(spy_archive(tmp_path))
		assert result.paths.archive.exists() and result.notices


def test_failed_staging_preserves_existing_archive_and_removes_temporaries(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify failed staging preserves existing archive and removes temporaries.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	archive=tmp_path/'app.pyz';archive.write_bytes(b'old version')
	blocked=tmp_path/'not-a-directory';blocked.write_text('file')
	with pytest.raises(OSError):inst.write_installation([(archive,b'new version'),(blocked/'launcher.desktop',b'launcher')])
	assert archive.read_bytes()==b'old version'
	assert sorted(p.name for p in tmp_path.iterdir())==['app.pyz','not-a-directory']


def test_packaging_extracted_application_retains_code_docs_and_icons() -> None:
	"""Verify packaging extracted application retains code docs and icons."""
	data=inst.archive_bytes(Path(inst.__file__).parents[1])
	from io import BytesIO
	with zipfile.ZipFile(BytesIO(data)) as z:
		assert {'__main__.py','tyx/ui/app.py','tyx/docs/instructions.md','tyx/assets/tyx-128.png'}<=set(z.namelist())
		assert not any('__pycache__' in name or name.startswith('tests/') for name in z.namelist())


def test_real_desktop_validator_and_mime_database(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify real desktop validator and mime database.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	for command in ('desktop-file-validate','update-mime-database','update-desktop-database'):
		if not shutil.which(command):pytest.skip(command+' unavailable')
	_,data=user_environment(tmp_path,monkeypatch,unusual=True)
	monkeypatch.setattr(inst,'check_python',lambda python:None)
	monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	result=inst.install_application(spy_archive(tmp_path));paths=result.paths
	subprocess.run(['desktop-file-validate',str(paths.desktop)],check=True,capture_output=True,text=True)
	subprocess.run(['update-mime-database',str(data/'mime')],check=True,capture_output=True,text=True)
	subprocess.run(['update-desktop-database',str(data/'applications')],check=True,capture_output=True,text=True)
	assert 'text/vnd.typst:*.typ' in (data/'mime/globs').read_text()
	assert inst.PROJECT_MIME+':*.typz' in (data/'mime/globs').read_text()
	assert inst.PROJECT_MIME in (data/'applications/mimeinfo.cache').read_text()
	assert inst.APP_ID+'.desktop' in (data/'applications/mimeinfo.cache').read_text()
	project=tmp_path/'Project with spaces.typz'
	with zipfile.ZipFile(project,'w') as archive:archive.writestr('main.typ','Hello')
	probe=subprocess.run(['/usr/bin/python3','-c','from gi.repository import Gio'],capture_output=True)
	if probe.returncode:pytest.skip('GIO Python bindings unavailable')
	script="""from gi.repository import Gio
import sys
kind=Gio.content_type_guess(sys.argv[1],None)[0]
assert kind==sys.argv[2],kind
app=Gio.AppInfo.get_default_for_type(kind,False)
assert app is not None and app.get_id()==sys.argv[3],app
"""
	subprocess.run(['/usr/bin/python3','-c',script,str(project),inst.PROJECT_MIME,paths.desktop.name],check=True,capture_output=True,text=True,timeout=10)



def test_real_gio_launcher_preserves_spaces_unicode_quotes_percent_and_multiple_files(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify real GIO launcher retains spaces unicode quotes percent.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	if not Path('/usr/bin/python3').exists():pytest.skip('system Python unavailable')
	probe=subprocess.run(['/usr/bin/python3','-c','from gi.repository import Gio'],capture_output=True)
	if probe.returncode:pytest.skip('GIO Python bindings unavailable')
	user_environment(tmp_path,monkeypatch,unusual=True)
	monkeypatch.setattr(inst,'check_python',lambda python:None);monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	result=inst.install_application(spy_archive(tmp_path))
	log=tmp_path/'argv.json';monkeypatch.setenv('TYPST_INSTALL_LAUNCH_LOG',str(log))
	documents=[tmp_path/'one space $d %f.typ',tmp_path/'other Δ "quoted".typz']
	for path in documents:path.write_text('Text')
	script='''from gi.repository import Gio
import sys,time,os
app=Gio.DesktopAppInfo.new_from_filename(sys.argv[1])
assert app
assert app.launch([Gio.File.new_for_path(name) for name in sys.argv[2:]],None)
deadline=time.monotonic()+5
while not os.path.exists(os.environ['TYPST_INSTALL_LAUNCH_LOG']) and time.monotonic()<deadline:time.sleep(.02)
'''
	subprocess.run(['/usr/bin/python3','-c',script,str(result.paths.desktop),*(str(p) for p in documents)],check=True,capture_output=True,text=True,timeout=10)
	assert json.loads(log.read_text())==[str(result.paths.archive),'--',*(str(p) for p in documents)]


def test_cache_refresh_notices_and_commands_do_not_use_a_shell(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify cache refresh notices and commands do not use a shell.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	user_environment(tmp_path,monkeypatch);commands=[]
	monkeypatch.setattr(inst.shutil,'which',lambda program:'/usr/bin/'+program)
	def run(command: str,**kwargs: Any) -> Any:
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
		assert kwargs['shell'] is False;commands.append(command)
		return SimpleNamespace(returncode=0,stdout='',stderr='')
	monkeypatch.setattr(inst.subprocess,'run',run)
	assert not inst.refresh_desktop(inst.install_paths())
	assert [Path(c[0]).name for c in commands]==['update-mime-database','update-desktop-database','kbuildsycoca6']
	monkeypatch.setattr(inst.shutil,'which',lambda program:None)
	assert len(inst.refresh_desktop(inst.install_paths()))==2


def test_dependency_probe_allows_missing_package_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
	"""Verify dependency probe allows missing package metadata.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	capsys : pytest.CaptureFixture[str]
		Fixture capturing standard output and standard error.
	"""
	import importlib
	from importlib import metadata
	captured=[]
	def run(arguments: list[str], **kwargs: object) -> SimpleNamespace:
		"""Simulate a subprocess result for the enclosing test.

		Parameters
		----------
		arguments : list[str]
			Arguments supplied to the command or component.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		SimpleNamespace
			Fixture or simulated result consumed by the test.
		"""
		captured.append(arguments[arguments.index('-c')+1]);return SimpleNamespace(returncode=0,stdout=json.dumps({'version':[3,14],'executable':'python','packages':[]}),stderr='')
	monkeypatch.setattr(inst.subprocess,'run',run)
	inst.check_python(tmp_path/'python')
	def missing(distribution: str) -> str:
		"""Return the missing for the installation.

		Parameters
		----------
		distribution : str
			Test case distribution supplied to this regression check.

		Returns
		-------
		str
			The missing for the installation.
		"""
		raise metadata.PackageNotFoundError(distribution)
	monkeypatch.setattr(metadata,'version',missing)
	monkeypatch.setattr(importlib,'import_module',lambda name:SimpleNamespace(TkVersion=9.0) if name=='tkinter' else SimpleNamespace())
	exec(captured[0],{})
	data=json.loads(capsys.readouterr().out)
	assert all(row[1] in ('Detected','Not needed') for row in data['packages'])
	assert next(row[2] for row in data['packages'] if row[0]=='typst')=='unknown'
