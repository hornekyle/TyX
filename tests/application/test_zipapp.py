"""Verify execution and resources from the archive, outside the source tree."""
from __future__ import annotations
from typing import Any


from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from build_zipapp import build


@pytest.fixture(scope='module')
def archive(tmp_path_factory: Any) -> Any:
	"""Return the archive for the zipapp.

	Parameters
	----------
	tmp_path_factory : object
		Test case tmp path factory supplied to this regression check.

	Returns
	-------
	object
		The archive for the zipapp.
	"""
	return build(tmp_path_factory.mktemp('zipapp') / 'writer.pyz')


def test_archive_root_and_cli(archive: Any, tmp_path: Path) -> None:
	"""Verify archive root and CLI.

	Parameters
	----------
	archive : object
		Test case archive supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	with zipfile.ZipFile(archive) as zipped:
		assert zipped.testzip() is None
		assert '__main__.py' in zipped.namelist()
		assert 'tyx/docs/instructions.md' in zipped.namelist()
		assert 'Spell checking' in zipped.read('tyx/docs/instructions.md').decode('utf-8')
		assert 'tyx/__init__.py' in zipped.namelist()
		assert not any('__pycache__' in name for name in zipped.namelist())
	result = subprocess.run([sys.executable, '-E', str(archive), '--help'], cwd=tmp_path, capture_output=True, text=True, timeout=20)
	assert result.returncode == 0, result.stderr
	assert 'document' in result.stdout


def test_archive_headless_lyx_inspection(archive: Any, tmp_path: Path) -> None:
	"""Verify archive headless LyX inspection.

	Parameters
	----------
	archive : object
		Test case archive supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	import json
	from tests.core.test_lyx import native
	path=tmp_path/'input.lyx';path.write_bytes(native())
	result=subprocess.run([sys.executable,'-E',str(archive),'--inspect-lyx',str(path),'--json'],cwd=tmp_path,capture_output=True,text=True,timeout=20)
	assert result.returncode==0,result.stderr
	assert json.loads(result.stdout)['valid']


def test_archive_resources_and_spawned_renderer(archive: Any, tmp_path: Path) -> None:
	"""Verify archive resources and spawned renderer.

	Parameters
	----------
	archive : object
		Test case archive supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	code = '''
import sys,time
sys.path.insert(0,sys.argv[1])
import tyx
from importlib.resources import files
from tyx.completion import symbols, emoji_symbols
assert emoji_symbols()[":face.smile"] == "😄"
assert files("tyx").joinpath("assets/emoji_symbols_LICENSE.md").is_file()
from tyx.markdown_help import HelpBook
book=HelpBook()
assert len(book.navigation()[3])==3
assert '700 ms' in book.read('editing/spelling.md')
assert book.resolve('editing/equations.md','../settings.md#keyboard-shortcuts')==('settings.md','keyboard-shortcuts')
from tyx.render import Renderer,Request
assert sys.argv[1] in tyx.__file__
assert symbols()['\\\\alpha']=='α'
assert files('tyx').joinpath('assets/tyx-32.png').read_bytes().startswith(b'\\x89PNG')
renderer=Renderer()
try:
 request=Request('$ x^2 + α $',root=sys.argv[2])
 renderer.request([request])
 deadline=time.monotonic()+25
 while request.key not in renderer.cache and time.monotonic()<deadline:
  renderer.poll()
  time.sleep(.01)
 result=renderer.cache[request.key]
 assert not result.error,result.error
 assert result.png.startswith(b'\\x89PNG')
finally:
 renderer.close()
'''
	result = subprocess.run([sys.executable, '-E', '-c', code, str(archive), str(tmp_path)], cwd=tmp_path, capture_output=True, text=True, timeout=35)
	assert result.returncode == 0, result.stderr


def test_archive_headless_lyx_import(archive: Any, tmp_path: Path) -> None:
	"""Verify archive headless LyX import.

	Parameters
	----------
	archive : object
		Test case archive supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx import native
	source=tmp_path/'input.lyx';output=tmp_path/'output.typ'
	source.write_bytes(native('\\begin_layout Standard\nImported text\n\\end_layout\n'))
	result=subprocess.run([sys.executable,'-E','-S',str(archive),'--import',str(source),'--output',str(output)],cwd=tmp_path,capture_output=True,text=True,timeout=20)
	assert result.returncode==0,result.stderr
	assert 'Imported text' in output.read_text()


def test_archive_renamed_to_tyx_accepts_requested_import_command(archive: Any, tmp_path: Path) -> None:
	"""Verify archive renamed to TyX accepts requested import command.

	Parameters
	----------
	archive : object
		Test case archive supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	import shutil
	from tests.core.test_lyx import native
	executable=tmp_path/'tyx';shutil.copy2(archive,executable);executable.chmod(0o755)
	(tmp_path/'input.lyx').write_bytes(native('\\begin_layout Standard\nImported text\n\\end_layout\n'))
	result=subprocess.run(['./tyx','--import','input.lyx','--output','output.typ'],cwd=tmp_path,capture_output=True,text=True,timeout=20)
	assert result.returncode==0,result.stderr
	assert 'Imported text' in (tmp_path/'output.typ').read_text()
