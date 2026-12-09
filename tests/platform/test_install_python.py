"""Verify installation retains virtual-environment identity.

Explicit installation interpreter selection preserves virtual environment
identity.
"""
from __future__ import annotations
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
import pytest
import typst
import pymupdf
from tyx.platform import installation as inst
from tests.platform.test_installation import user_environment,spy_archive


def test_python_selection_defaults_validation_and_no_silent_fallback(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify python selection defaults validation and no silent fallback.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	sentinel=Path('/system/python3');monkeypatch.setattr(inst,'system_python',lambda:sentinel)
	assert inst.resolve_python('')==inst.resolve_python(None)==sentinel
	assert inst.resolve_python('  ')==sentinel
	for value in (2,b'python3','bad\0path','one\ntwo'):
		with pytest.raises(ValueError):inst.resolve_python(value)
	with pytest.raises(OSError,match='not found'):inst.resolve_python(tmp_path/'missing')
	file=tmp_path/'not executable';file.write_text('text');file.chmod(0o644)
	with pytest.raises(OSError,match='not executable'):inst.resolve_python(file)
	link=tmp_path/'Portable Python';link.symlink_to(sys.executable)
	assert inst.resolve_python('"'+str(link)+'"')==link
	monkeypatch.setenv('MY_INSTALL_PYTHON',str(link))
	assert inst.resolve_python('$MY_INSTALL_PYTHON')==link
	monkeypatch.setenv('PATH',str(tmp_path))
	assert inst.resolve_python('Portable Python')==link


def test_missing_custom_python_leaves_installation_untouched(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify missing custom python leaves installation untouched.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	home,_=user_environment(tmp_path,monkeypatch)
	def forbidden() -> None:
		"""Return the forbidden for the install python."""
		raise AssertionError('Unexpected system Python fallback')
	monkeypatch.setattr(inst,'system_python',forbidden)
	with pytest.raises(OSError,match='not found'):inst.install_application(spy_archive(tmp_path),python_executable=tmp_path/'absent')
	assert not (home/'.local').exists()


def test_real_virtual_environment_packages_and_symlink_used_by_desktop_launcher(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify real virtual environment packages.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	base=inst.system_python()
	probe=subprocess.run([str(base),'-c','from gi.repository import Gio; import tkinter,PIL'],capture_output=True)
	if probe.returncode:pytest.skip('system GUI/Pillow dependencies unavailable')
	user_environment(tmp_path,monkeypatch);monkeypatch.delenv('PYTHONPATH',raising=False)
	environment=tmp_path/'Environment with spaces %F'
	subprocess.run([str(base),'-m','venv','--without-pip','--system-site-packages',str(environment)],check=True,capture_output=True,text=True,timeout=30)
	python=environment/'bin/python3'
	assert python.is_symlink()
	query=subprocess.run([str(python),'-c','import sysconfig;print(sysconfig.get_path("purelib"))'],check=True,capture_output=True,text=True)
	site=Path(query.stdout.strip());shutil.copytree(Path(typst.__file__).parent,site/'typst')
	shutil.copytree(Path(pymupdf.__file__).parent,site/'pymupdf')
	(site/'install_environment_marker.py').write_text('VALUE="selected virtual environment"\n')
	source=tmp_path/'venv-spy.pyz'
	with zipfile.ZipFile(source,'w') as z:
		z.writestr('__main__.py','import sys,os,json,typst,install_environment_marker\nfrom pathlib import Path\nPath(os.environ["TYPST_INSTALL_LAUNCH_LOG"]).write_text(json.dumps({"executable":sys.executable,"prefix":sys.prefix,"typst":typst.__file__,"marker":install_environment_marker.VALUE,"args":sys.argv[1:]}))\n')
		z.writestr('tyx/app.py','# fixture\n')
	monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	def forbidden() -> None:
		"""Return the forbidden for the install python."""
		raise AssertionError('Explicit Python must not select the system Python')
	monkeypatch.setattr(inst,'system_python',forbidden)
	result=inst.install_application(source,python_executable=str(python))
	assert result.python==python and python.resolve()!=python
	assert inst.desktop_argument(python) in result.paths.desktop.read_text()
	log=tmp_path/'launch.json';monkeypatch.setenv('TYPST_INSTALL_LAUNCH_LOG',str(log))
	script='''from gi.repository import Gio
import sys,time,os
assert Gio.DesktopAppInfo.new_from_filename(sys.argv[1]).launch([],None)
deadline=time.monotonic()+5
while not os.path.exists(os.environ['TYPST_INSTALL_LAUNCH_LOG']) and time.monotonic()<deadline:time.sleep(.02)
'''
	subprocess.run([str(base),'-c',script,str(result.paths.desktop)],check=True,capture_output=True,text=True,timeout=10)
	info=json.loads(log.read_text())
	assert info['executable']==str(python) and info['prefix']==str(environment)
	assert Path(info['typst']).is_relative_to(site)
	assert info['marker']=='selected virtual environment'
