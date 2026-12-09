"""Native builds use independent archive snapshots and atomic PDF replacement."""
from __future__ import annotations
from pathlib import Path
import time
import pymupdf
from tests.services.test_typz import make_archive
from tyx.services.native_build import NativeBuildRunner, NativeBuildResult


def finish(runner: NativeBuildRunner) -> NativeBuildResult:
	"""Finish the native build.

	Parameters
	----------
	runner : NativeBuildRunner
		Test case runner supplied to this regression check.

	Returns
	-------
	NativeBuildResult
		Fixture or simulated result consumed by the test.
	"""
	deadline=time.monotonic()+20;result=None
	while result is None and time.monotonic()<deadline:result=runner.poll();time.sleep(.02)
	assert result is not None
	return result


def test_native_archive_build_compiles_nested_entrypoint_and_root_includes(tmp_path: Path) -> None:
	"""Verify native archive build compiles nested entrypoint and root includes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	archive=tmp_path/'source.typz';make_archive(archive);output=tmp_path/'result.pdf';runner=NativeBuildRunner()
	try:
		runner.start(archive,output,archive=True);workspace=Path(runner.workspace.name);result=finish(runner)
		assert result.code==0 and result.output==output and output.read_bytes().startswith(b'%PDF-')
		with pymupdf.open(output) as pdf:assert 'Shared heading' in ''.join(page.get_text() for page in pdf)
		assert not runner.busy and not workspace.exists()
	finally:runner.close()


def test_failed_native_compile_retains_previous_output(tmp_path: Path) -> None:
	"""Verify failed native compile retains previous output.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'bad.typ';source.write_text('#unknown-function()');output=tmp_path/'result.pdf';output.write_bytes(b'previous output')
	runner=NativeBuildRunner()
	try:
		runner.start(source,output,root=tmp_path);result=finish(runner)
		assert result.code!=0 and result.message and output.read_bytes()==b'previous output'
	finally:runner.close()


def test_native_stop_terminates_compiler_and_releases_workspace(tmp_path: Path) -> None:
	"""Verify native stop terminates compiler and releases workspace.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source=tmp_path/'slow.typ';source.write_text('#for x in range(100000) [Hello #x]');output=tmp_path/'result.pdf';runner=NativeBuildRunner()
	try:
		runner.start(source,output,root=tmp_path);workspace=Path(runner.workspace.name);runner.stop();result=finish(runner)
		assert result.code==130 and not runner.busy and not workspace.exists() and not output.exists()
	finally:runner.close()


def test_archive_changed_after_build_request_is_rejected(tmp_path: Path) -> None:
	"""Verify archive changed after build request is rejected.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	archive=tmp_path/'source.typz';make_archive(archive);output=tmp_path/'result.pdf';runner=NativeBuildRunner()
	try:
		runner.start(archive,output,archive=True,digest=b'wrong version');result=finish(runner)
		assert result.code!=0 and 'changed after' in result.message and not output.exists()
	finally:runner.close()


def test_native_source_build_uses_configured_root(tmp_path: Path) -> None:
	"""Verify native source build uses configured root.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	chapter=tmp_path/'chapters';chapter.mkdir();source=chapter/'main.typ'
	source.write_text('#include "/shared.typ"');(tmp_path/'shared.typ').write_text('Configured source root')
	output=tmp_path/'result.pdf';runner=NativeBuildRunner()
	try:
		runner.start(source,output,root=tmp_path);result=finish(runner)
		assert result.code==0,result.message
		with pymupdf.open(output) as pdf:assert 'Configured source root' in ''.join(page.get_text() for page in pdf)
	finally:runner.close()


def test_archive_failure_reports_member_locations_and_include_trace(tmp_path: Path) -> None:
	"""Verify archive failure reports member locations and include trace.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	archive=tmp_path/'source.typz'
	make_archive(archive,members={'typst.toml':b'[project]\nentrypoint="main.typ"',
		'main.typ':b'#include "chapters/bad.typ"',
		'chapters/bad.typ':b'Hello\n#let x =\n#let y ='})
	output=tmp_path/'result.pdf';runner=NativeBuildRunner()
	try:
		runner.start(archive,output,archive=True);result=finish(runner)
		assert result.code!=0 and not output.exists()
		assert result.message.count('error: expected expression')==2
		assert 'chapters/bad.typ:2:8' in result.message and 'chapters/bad.typ:3:8' in result.message
		assert '#let x =' in result.message and '^' in result.message
		assert 'while including' in result.message and 'main.typ:1:1' in result.message
		assert 'tyx-project-' not in result.message and 'tyx-compile-' not in result.message
	finally:runner.close()
