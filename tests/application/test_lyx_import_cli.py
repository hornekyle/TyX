"""Exercise headless conversion, explicit output and original-file protection."""
from __future__ import annotations
import gzip
import os
from pathlib import Path
import subprocess
import sys
import pytest
from tests.application.test_lyx_inspection import invoke
from tests.core.test_lyx import native
from tests.core.test_lyx_import import inset, paragraph
from tests.core.test_lyx_labels import raw
from tyx.services.lyx import import_lyx_file


def test_cli_writes_the_same_conversion_as_gui_import(tmp_path: Path) -> None:
	"""Verify CLI writes the same conversion as GUI import.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'input file.lyx';output=tmp_path/'output file.typ'
	data=native(paragraph('Standard',inset('Flex Wrapper',paragraph('Plain Layout','Code '+raw(r'\pyv{weight}')))))
	source.write_bytes(data);before=source.stat().st_mtime_ns
	result=invoke('--import',str(source),'--output',str(output))
	assert result.returncode==0,result.stderr
	assert output.read_bytes()==import_lyx_file(source).text.encode('utf-8')
	assert '#PyV()[\n`weight`\n]' in output.read_text()
	assert source.read_bytes()==data and source.stat().st_mtime_ns==before
	assert sorted(path.name for path in tmp_path.iterdir())==['input file.lyx','output file.typ']


def test_cli_import_runs_without_tk_typst_or_renderer_imports(tmp_path: Path) -> None:
	"""Verify CLI import runs without Tk Typst or renderer imports.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'input.lyx';output=tmp_path/'output.typ';source.write_bytes(native(paragraph('Standard',inset(r'Formula $\alpha$',''))))
	code='''import sys
from tyx.application.cli import main
sys.argv=['tyx','--import',sys.argv[1],'--output',sys.argv[2]]
main()
assert not any(name=='tkinter' or name=='typst' or name.startswith(('tkinter.','tyx.ui.','PIL.')) for name in sys.modules)
'''
	result=subprocess.run([sys.executable,'-c',code,str(source),str(output)],capture_output=True,text=True,timeout=20)
	assert result.returncode==0,result.stderr
	assert '$α$' in output.read_text()


def test_cli_gzip_input_and_existing_output_replacement(tmp_path: Path) -> None:
	"""Verify CLI gzip input and existing output replacement.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'compressed.lyx';output=tmp_path/'output.typ'
	source.write_bytes(gzip.compress(native(paragraph('Standard','Converted text'))))
	output.write_text('Old output')
	result=invoke('--output',str(output),'--import',str(source))
	assert result.returncode==0 and 'Converted text' in output.read_text()
	assert 'Old output' not in output.read_text()


@pytest.mark.parametrize('alias',['same','symlink','hardlink'])
def test_cli_refuses_output_aliases_of_the_original(tmp_path: Path, alias: str) -> None:
	"""Verify CLI refuses output aliases of the original.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	alias : str
		Test case alias supplied to this regression check.
	"""
	source=tmp_path/'input.lyx';source.write_bytes(native(paragraph('Standard','Original')));original=source.read_bytes()
	output=source if alias=='same' else tmp_path/'alias.typ'
	if alias=='symlink':output.symlink_to(source)
	elif alias=='hardlink':os.link(source,output)
	result=invoke('--import',str(source),'--output',str(output))
	assert result.returncode==1 and 'must not overwrite' in result.stderr
	assert source.read_bytes()==original


def test_failed_import_preserves_existing_output_and_reports_errors(tmp_path: Path) -> None:
	"""Verify failed import preserves existing output and reports errors.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'input.lyx';output=tmp_path/'output.typ'
	source.write_bytes(b'not LyX');output.write_text('Keep existing output')
	for path in (source,tmp_path/'absent.lyx'):
		result=invoke('--import',str(path),'--output',str(output))
		assert result.returncode==1 and result.stderr and 'Traceback' not in result.stderr
		assert output.read_text()=='Keep existing output'
	source.write_bytes(native())
	result=invoke('--import',str(source),'--output',str(tmp_path/'missing'/'output.typ'))
	assert result.returncode==1 and 'Traceback' not in result.stderr
	assert not list(tmp_path.glob('.tyx-import-*'))


def test_conversion_warnings_are_reported_without_failing_import(tmp_path: Path) -> None:
	"""Verify conversion warnings are reported without failing import.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'input.lyx';output=tmp_path/'output.typ'
	source.write_bytes(native(paragraph('Standard',inset(r'Formula $\unsupportedcommand$',''))))
	result=invoke('--import',str(source),'--output',str(output))
	assert result.returncode==0 and 'Warning, line' in result.stderr
	assert 'untranslated math' in output.read_text()


@pytest.mark.parametrize('arguments',[
	['--import','input.lyx'],['--output','output.typ'],
	['--import','input.lyx','--output','output.typ','main.typ'],
	['--import','input.lyx','--output','output.typ','--inspect-lyx','input.lyx'],
	['--import','input.lyx','--output','output.typ','--json'],
	['--import','input.lyx','--output','output.typ','--tree'],
	['--import','input.lyx','--output','output.typ','--repair-window-buttons'],
	['--import','input.lyx','--output','output.typ','--render-threads','4'],
])
def test_cli_rejects_incomplete_or_conflicting_import_options(arguments: list[str]) -> None:
	"""Verify CLI rejects incomplete or conflicting import options.

	Parameters
	----------
	arguments : list[str]
		Arguments supplied to the command or component.
	"""
	assert invoke(*arguments).returncode==2
