"""Verify inspection is usable without GUI imports or source modification."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import sys
import pytest
from tests.core.test_lyx import native


def invoke(*arguments: str) -> subprocess.CompletedProcess[str]:
	"""Invoke the LyX inspection.

	Parameters
	----------
	*arguments : tuple, optional
		Additional positional values supplied by the caller.

	Returns
	-------
	subprocess.CompletedProcess[str]
		Fixture or simulated result consumed by the test.
	"""
	return subprocess.run([sys.executable,'-m','tyx',*arguments],capture_output=True,text=True,timeout=20)


def test_cli_json_tree_and_read_only_loading(tmp_path: Path) -> None:
	"""Verify CLI JSON tree and read only loading.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'input.lyx'
	source=native('\\begin_layout Standard\n\\begin_inset Graphics\nfilename missing.png\n\\end_inset\n\\end_layout\n')
	path.write_bytes(source);before=path.stat().st_mtime_ns
	result=invoke('--inspect-lyx',str(path),'--json','--tree')
	assert result.returncode==0,result.stderr
	report=json.loads(result.stdout)
	assert report['valid'] and report['source']==source.decode()
	assert report['layouts']=={'Standard':1} and report['insets']=={'Graphics':1}
	assert report['tree'][0]['parent'] is None
	assert path.read_bytes()==source and path.stat().st_mtime_ns==before
	assert sorted(p.name for p in tmp_path.iterdir())==['input.lyx']
	text=invoke('--inspect-lyx',str(path),'--tree')
	assert text.returncode==0 and 'structural inspection' in text.stdout
	assert "layout 'Standard'" in text.stdout


def test_inspector_does_not_import_gui_renderer_or_evaluate_preamble(tmp_path: Path) -> None:
	"""Verify inspector does not import GUI renderer or evaluate preamble.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'input.lyx'
	path.write_bytes(native(header='\\begin_preamble\n\\input{missing.tex}\n\\end_preamble\n'))
	code='''import sys
from tyx.application.cli import main
sys.argv=['tyx','--inspect-lyx',sys.argv[1],'--json']
main()
assert not any(name=='tkinter' or name=='typst' or name.startswith(('tkinter.','tyx.ui.','PIL.')) for name in sys.modules)
'''
	result=subprocess.run([sys.executable,'-c',code,str(path)],capture_output=True,text=True,timeout=20)
	assert result.returncode==0,result.stderr
	assert json.loads(result.stdout)['valid']


def test_cli_failure_status_and_machine_readable_invalid_bytes(tmp_path: Path) -> None:
	"""Verify CLI failure status and machine readable invalid bytes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'broken.lyx';path.write_bytes(b'\\lyxformat 620\n\xff')
	result=invoke('--inspect-lyx',str(path),'--json','--tree')
	assert result.returncode==1
	report=json.loads(result.stdout)
	assert not report['valid'] and report['source'].endswith('\udcff')
	assert invoke('--inspect-lyx',str(tmp_path/'absent.lyx')).returncode==1


@pytest.mark.parametrize('arguments',[
	['--json'],['--tree'],['--inspect-lyx','input.lyx','main.typ'],
	['--inspect-lyx','input.lyx','--render-threads','4'],
	['--inspect-lyx','input.lyx','--repair-window-buttons'],
])
def test_cli_rejects_ambiguous_actions(arguments: list[str]) -> None:
	"""Verify CLI rejects ambiguous actions.

	Parameters
	----------
	arguments : list[str]
		Arguments supplied to the command or component.
	"""
	assert invoke(*arguments).returncode==2
