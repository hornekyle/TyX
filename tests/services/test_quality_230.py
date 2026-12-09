"""Build lifecycle and portable help-link edge cases."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import os
import signal
import shlex
import sys
import time
import pytest
from tyx.services.build import BuildRunner
from tyx.ui.dialogs.help import HelpBook


@pytest.mark.parametrize('target',['..%5c..%5csecret.md','..\\secret.md','bad%00file.md'])
def test_help_rejects_nonportable_or_control_paths(target: Any) -> None:
	"""Verify help rejects nonportable or control paths.

	Parameters
	----------
	target : object
		Destination or indexed target for the operation.
	"""
	with pytest.raises(ValueError):HelpBook().resolve('editing/index.md',target)


@pytest.mark.skipif(os.name=='nt',reason='POSIX signal/process-group semantics')
@pytest.mark.parametrize('close',[False,True])
def test_stop_or_close_finishes_build_that_ignores_termination(tmp_path: Path,close: Any) -> None:
	"""Verify stop or close finishes build that ignores termination.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	close : object
		Whether to close the dialog after successfully applying changes.
	"""
	runner=BuildRunner()
	try:
		code='import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);print("ready",flush=True);time.sleep(30)'
		runner.start(shlex.quote(sys.executable)+' -c '+shlex.quote(code),tmp_path)
		deadline=time.monotonic()+5;output=''
		while 'ready' not in output and time.monotonic()<deadline:output+=runner.drain();time.sleep(.01)
		assert 'ready' in output
		future=runner.future;start=time.monotonic()
		runner.close() if close else runner.stop()
		assert time.monotonic()-start<.5
		assert 'ready' in future.result(timeout=5)
	finally:
		if runner.future is not None and not runner.future.done():
			try:os.killpg(runner.process.pid,signal.SIGKILL)
			except ProcessLookupError:pass
		runner.close()


def test_failed_build_worker_submission_cleans_process_and_pipe(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify failed build worker submission cleans process and pipe.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	runner=BuildRunner();processes=[]
	from tyx.services import build
	original=build.subprocess.Popen
	def record(*args: Any,**kwargs: Any) -> Any:
		"""Record the quality 230.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		process=original(*args,**kwargs);processes.append(process);return process
	monkeypatch.setattr(build.subprocess,'Popen',record)
	monkeypatch.setattr(runner.pool,'submit',lambda *args:(_ for _ in ()).throw(RuntimeError('Worker unavailable')))
	try:
		command=shlex.quote(sys.executable)+' -c '+shlex.quote('import time;time.sleep(30)')
		with pytest.raises(RuntimeError,match='Worker unavailable'):runner.start(command,tmp_path)
		assert runner.process is None and runner.future is None
		assert processes[0].poll() is not None and processes[0].stdout.closed
	finally:runner.close()
