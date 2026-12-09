"""Process-isolated python-typst builds with atomic temporary PDF output."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import tempfile
from threading import Thread
import time
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
	from multiprocessing.connection import Connection
	from multiprocessing.process import BaseProcess


@dataclass(frozen=True)
class NativeBuildJob:
	source: Path
	output: Path
	workspace: Path
	archive: bool=False
	root: Path | None=None
	digest: bytes | None=None


@dataclass(frozen=True)
class NativeBuildResult:
	code: int
	message: str
	output: Path | None=None


def compile_job(job: NativeBuildJob, sender: Connection) -> None:
	"""Compile a saved project without accessing Tk or its live working files.

	Parameters
	----------
	job : NativeBuildJob
		Captured source, output and extraction workspace.
	sender : multiprocessing.connection.Connection
		Result pipe owned by the child process.
	"""
	project=None;temporary=None
	try:
		import typst
		from tyx.services.compilation import preview_fonts
		tempfile.tempdir=str(job.workspace)
		if job.archive:
			from tyx.services.typz import ArchiveProject
			project=ArchiveProject(job.source)
			if job.digest is not None and project.digest!=job.digest:raise ValueError('The archive changed after this build started. Build again to use the new version.')
			root=project.root;entry=root/project.entry
		else:entry=job.source.resolve();root=(job.root or entry.parent).resolve()
		if not entry.is_relative_to(root):raise ValueError('The entrypoint is outside the configured root directory.')
		if entry.suffix.lower()!='.typ':raise ValueError('Native builds require a Typst source file or .typz project.')
		data: object=cast(Any,typst).compile(str(entry),root=str(root),format='pdf',font_paths=preview_fonts())
		if not isinstance(data,bytes) or not data.startswith(b'%PDF-'):raise ValueError('Typst did not return a PDF document.')
		fd,temporary=tempfile.mkstemp(prefix='.tyx-pdf-',suffix='.pdf',dir=job.output.parent)
		with os.fdopen(fd,'wb') as output:output.write(data);output.flush();os.fsync(output.fileno())
		os.replace(temporary,job.output);temporary=None
		result=NativeBuildResult(0,'python-typst build succeeded.',job.output)
	except Exception as error:result=NativeBuildResult(1,build_diagnostic(error,project.root if project is not None else None))
	finally:
		if temporary is not None:Path(temporary).unlink(missing_ok=True)
		if project is not None:project.close()
	try:sender.send(result)
	finally:sender.close()


def build_diagnostic(error: Exception, root: Path | None=None) -> str:
	"""Keep compiler source locations, excerpts and traces in build failures.

	Parameters
	----------
	error : Exception
		Compiler diagnostic or ordinary build failure.
	root : pathlib.Path, optional
		Temporary archive root to remove from displayed member paths.

	Returns
	-------
	str
		Bounded diagnostic suitable for the result pipe and Build output.
	"""
	detail=getattr(error,'diagnostic',None)
	message=detail if isinstance(detail,str) and detail.strip() else str(error) or type(error).__name__
	if root is not None:
		prefixes=[str(root),root.as_posix()]
		try:
			relative=os.path.relpath(root);prefixes.extend((relative,Path(relative).as_posix()))
		except ValueError:pass  # Windows roots may be on a different drive.
		for prefix in prefixes:
			for separator in ('/',os.sep):message=message.replace(prefix+separator,'')
	return message if len(message)<=16000 else message[:16000]+'\n[Further diagnostics truncated.]'


class NativeBuildRunner:
	"""Own one cancellable compiler process and its temporary extraction files."""
	def __init__(self) -> None:
		"""Initialize the native build runner."""
		self.process: BaseProcess | None=None;self.receiver: Connection | None=None
		self.workspace: tempfile.TemporaryDirectory[str] | None=None
		self.result: NativeBuildResult | None=None;self.stopping=0.0;self.closed=False

	@property
	def busy(self) -> bool:
		"""Report whether a compilation or cancellation is in progress.

		Returns
		-------
		bool
			Whether another native job must wait.
		"""
		return self.process is not None

	def start(self, source: Path, output: Path, *, archive: bool=False, root: Path | None=None, digest: bytes | None=None) -> None:
		"""Launch a fresh compiler process using captured immutable job settings.

		Parameters
		----------
		source : pathlib.Path
			Saved source or project archive.
		output : pathlib.Path
			Persistent-for-session temporary PDF path.
		archive : bool, optional
			Extract and build the archive entrypoint.
		root : pathlib.Path, optional
			Configured root for a loose Typst source file.
		digest : bytes, optional
			Archive version captured when the user requested the build.
		"""
		if self.closed or self.busy:raise RuntimeError('A native build is already running or the runner is closed.')
		self.workspace=tempfile.TemporaryDirectory(prefix='tyx-compile-',ignore_cleanup_errors=True)
		import multiprocessing
		context=multiprocessing.get_context('spawn');receiver,sender=context.Pipe(duplex=False)
		self.receiver=receiver;self.result=None;self.stopping=0
		job=NativeBuildJob(source,output,Path(self.workspace.name),archive,root,digest)
		self.process=context.Process(target=compile_job,args=(job,sender),daemon=True)
		try:self.process.start()
		except Exception:
			receiver.close();sender.close();self.receiver=None;self.process=None;self.workspace.cleanup();self.workspace=None;raise
		sender.close()

	def poll(self) -> NativeBuildResult | None:
		"""Collect a result without blocking the GUI event loop.

		Returns
		-------
		NativeBuildResult or None
			Completed job status, or no result yet.
		"""
		process=self.process
		if process is None:return None
		if self.receiver is not None and self.result is None and self.receiver.poll():
			try:self.result=self.receiver.recv()
			except (EOFError,OSError):pass
		if self.stopping and process.is_alive() and time.monotonic()-self.stopping>.5:process.kill()
		if process.is_alive():return None
		process.join(timeout=0)
		if self.receiver is not None and self.result is None and self.receiver.poll():
			try:self.result=self.receiver.recv()
			except (EOFError,OSError):pass
		result=NativeBuildResult(130,'Build stopped.') if self.stopping else self.result or NativeBuildResult(1,f'Compiler process exited without a result (status {process.exitcode}).')
		if self.receiver is not None:self.receiver.close()
		if self.workspace is not None:self.workspace.cleanup()
		self.workspace=None;self.receiver=None;self.process=None;self.result=None;self.stopping=0
		return result

	def stop(self) -> None:
		"""Request termination; polling completes cleanup after the worker exits."""
		if self.process is not None and not self.stopping:
			self.stopping=time.monotonic()
			if self.process.is_alive():self.process.terminate()

	def close(self) -> None:
		"""Stop compilation and release resources without waiting on the UI thread."""
		if self.closed:return
		self.closed=True;self.stop()
		process=self.process;workspace=self.workspace;receiver=self.receiver
		self.process=None;self.workspace=None;self.receiver=None
		if process is not None:Thread(target=reap_build,args=(process,workspace,receiver),daemon=True).start()
		elif workspace is not None:workspace.cleanup()


def reap_build(process: BaseProcess, workspace: tempfile.TemporaryDirectory[str] | None, receiver: Connection | None) -> None:
	"""Finish shutdown away from Tk if a compiler was still terminating.

	Parameters
	----------
	process : multiprocessing.process.BaseProcess
		Compiler process being stopped.
	workspace : tempfile.TemporaryDirectory or None
		Extraction workspace to remove after the process releases it.
	receiver : multiprocessing.connection.Connection or None
		Unused result pipe.
	"""
	process.join(timeout=1)
	if process.is_alive():process.kill();process.join()
	if receiver is not None:receiver.close()
	if workspace is not None:workspace.cleanup()
