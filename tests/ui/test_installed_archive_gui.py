"""Verify the installed archive starts and opens documents.

The real installed archive starts with the distribution's Python and opens
files.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


import json
import os
from pathlib import Path
import shutil
import subprocess
import typst
import pymupdf
import tkinterdnd2
from tests.ui.test_gui import app,pytestmark
from tests.platform.test_installation import user_environment
from tyx.platform import installation as inst


def test_real_installed_archive_runs_under_system_python(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify real installed archive runs under system python.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	user_environment(tmp_path,monkeypatch)
	# Make the already downloaded ABI3 binding available to the system Python
	# in an isolated test directory; no distribution packages are modified.
	dependencies=tmp_path/'test-dependencies';dependencies.mkdir()
	for name,module in (('typst',typst),('pymupdf',pymupdf),('tkinterdnd2',tkinterdnd2)):
		shutil.copytree(Path(module.__file__).parent,dependencies/name)
	monkeypatch.setenv('PYTHONPATH',str(dependencies))
	monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	result=inst.install_application(Path(inst.__file__).parents[1])
	assert result.python==Path('/usr/bin/python3')
	documents=[tmp_path/'First space.typ',tmp_path/'Second Δ.typ']
	for path in documents:path.write_text('A plain Typst document.\n')
	script='''import json,sys
sys.path.insert(0,sys.argv[1])
from tyx.app import Application
from pathlib import Path
root=Application(sys.argv[2:]);root.update()
try:
 assert root.file_drops.available,root.file_drops.error
 paths=[str(tab.document.path) for tab in root.tabs if tab.document.path]
 assert paths==sys.argv[2:],paths
 print(json.dumps({"python":sys.executable,"documents":paths}))
finally:root.destroy()
'''
	environment=os.environ.copy();environment['TYX_CONFIG_DIR']=str(tmp_path/'installed-config')
	run=subprocess.run([str(result.python),'-c',script,str(result.paths.archive),*(str(p) for p in documents)],env=environment,check=True,capture_output=True,text=True,timeout=30)
	info=json.loads(run.stdout.strip().splitlines()[-1])
	assert info['python']=='/usr/bin/python3' and info['documents']==list(map(str,documents))
