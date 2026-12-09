"""Build configuration and background command execution."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import shlex
import sys
import time
import pytest
from tyx.services.build import BuildRunner, build_spec
from tyx.core.document import Document


def test_build_directories_and_quoted_placeholders(tmp_path: Path) -> None:
	"""Verify build directories and quoted placeholders.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	folder = tmp_path/'folder with spaces'; folder.mkdir()
	out = folder/'output'; out.mkdir()
	doc = Document(path=folder/'notes file.typ')
	command,cwd = build_spec('tool {file} {name} {stem} {directory}','output',doc)
	assert cwd==out
	assert shlex.split(command)==['tool',str(doc.path),doc.path.name,doc.path.stem,str(folder)]
	assert build_spec('tool',str(tmp_path),doc)[1]==tmp_path
	with pytest.raises(ValueError): build_spec('tool','absent',doc)
	with pytest.raises(ValueError): build_spec('tool','.',Document())


def test_build_runs_without_blocking_and_collects_output(tmp_path: Path) -> None:
	"""Verify build runs without blocking and collects output.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	runner = BuildRunner()
	try:
		runner.start(shlex.quote(sys.executable)+' -c '+shlex.quote('import os; print(os.getcwd()); raise SystemExit(3)'),tmp_path)
		deadline = time.monotonic()+10
		result = runner.poll()
		while result is None and time.monotonic()<deadline:
			time.sleep(.01); result=runner.poll()
		assert result[0]==3 and str(tmp_path) in result[1]
	finally: runner.close()


def test_build_streams_partial_lines_before_process_exits(tmp_path: Path) -> None:
	"""Verify build streams partial lines before process exits.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	runner=BuildRunner()
	try:
		code='import os,time; os.write(1,"α progress".encode()); time.sleep(.7); os.write(2,b" done\\n")'
		runner.start(shlex.quote(sys.executable)+' -c '+shlex.quote(code),tmp_path)
		deadline=time.monotonic()+5;partial=''
		while not partial and time.monotonic()<deadline:
			partial+=runner.drain();time.sleep(.01)
		assert partial=='α progress' and not runner.future.done()
		result=None
		while result is None and time.monotonic()<deadline:
			result=runner.poll();time.sleep(.01)
		assert result==(0,'α progress done\n')
		assert runner.drain()==' done\n'
	finally:runner.close()
