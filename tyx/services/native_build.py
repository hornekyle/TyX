"""Isolated Typst builds with atomic temporary PDF output."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import tempfile
import shutil
import subprocess
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Event, Lock, Timer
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


class ArchiveCliBuild:
	"""Compile an extracted archive with the CLI in a cancellable worker.

	A blank argument field uses the original process-isolated Python compiler
	instead. This job is created only for explicitly configured CLI builds.
	"""

	def __init__(self, source: Path, output: Path, digest: bytes | None, arguments: tuple[str,...]) -> None:
		self.source=source;self.output=output;self.digest=digest;self.arguments=arguments
		self.cancelled=Event();self.lock=Lock()
		self.process: subprocess.Popen[bytes] | None=None

	def run(self) -> NativeBuildResult:
		"""Extract the saved archive, compile and atomically publish the PDF."""
		project=None;temporary=None
		try:
			if self.cancelled.is_set():return NativeBuildResult(130,'Build stopped.')
			executable=shutil.which('typst')
			if executable is None:
				raise ValueError('Archive CLI arguments require the Typst executable on PATH. Install Typst or clear the Archive Typst CLI arguments field to use python-typst.')
			from tyx.services.typz import ArchiveProject
			project=ArchiveProject(self.source)
			if self.digest is not None and project.digest!=self.digest:
				raise ValueError('The archive changed after this build started. Build again to use the new version.')
			root=project.root;entry=root/project.entry
			if not entry.is_relative_to(root) or entry.suffix.lower()!='.typ':
				raise ValueError('Invalid archive entrypoint.')
			fd,name=tempfile.mkstemp(prefix='.tyx-archive-',suffix='.pdf',dir=self.output.parent)
			temporary=Path(name);os.close(fd)
			command=[os.path.abspath(executable),'compile','--root',str(root),'--format','pdf',
				*self.arguments,'--',str(entry),str(temporary)]
			with tempfile.TemporaryFile() as log:
				# Serialize process publication with cancellation. The UI can
				# cancel during extraction without letting a compiler start later.
				with self.lock:
					if self.cancelled.is_set():return NativeBuildResult(130,'Build stopped.')
					process=self.process=subprocess.Popen(command,cwd=root,stdin=subprocess.DEVNULL,
						stdout=log,stderr=subprocess.STDOUT)
				try:code=process.wait()
				finally:
					with self.lock:self.process=None
				log.seek(0);diagnostics=log.read(16001).decode('utf-8',errors='replace').strip()
			if self.cancelled.is_set():return NativeBuildResult(130,'Build stopped.')
			message=build_diagnostic(RuntimeError(diagnostics),root) if diagnostics else ''
			if code!=0:return NativeBuildResult(code,message or f'Typst CLI exited with status {code}.')
			with temporary.open('rb') as stream:
				if stream.read(5)!=b'%PDF-':raise ValueError('Typst did not produce a PDF document.')
			with self.lock:
				if self.cancelled.is_set():return NativeBuildResult(130,'Build stopped.')
				os.replace(temporary,self.output);temporary=None
			return NativeBuildResult(0,'Typst CLI build succeeded.'+('\n'+message if message else ''),self.output)
		except Exception as error:return NativeBuildResult(1,build_diagnostic(error,project.root if project is not None else None))
		finally:
			if temporary is not None:temporary.unlink(missing_ok=True)
			if project is not None:project.close()

	def stop(self, *, force: bool=False) -> None:
		"""Prevent a pending launch or terminate the running CLI process."""
		with self.lock:
			self.cancelled.set()
			process=self.process
			if process is not None:
				try:process.kill() if force else process.terminate()
				except ProcessLookupError:pass


class NativeBuildRunner:
	"""Own one cancellable compiler process and its temporary extraction files."""
	def __init__(self) -> None:
		"""Initialize the native build runner."""
		self.process: BaseProcess | None=None;self.receiver: Connection | None=None
		self.cli: ArchiveCliBuild | None=None
		self.workspace: tempfile.TemporaryDirectory[str] | None=None
		self.future: Future[NativeBuildResult] | None=None
		self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='native-build-result')
		self.stop_timer: Timer | None=None
		self.stopping=False;self.closed=False

	@property
	def busy(self) -> bool:
		"""Report whether a compilation or cancellation is in progress.

		Returns
		-------
		bool
			Whether another native job must wait.
		"""
		return self.process is not None or self.cli is not None

	def start(self, source: Path, output: Path, *, archive: bool=False, root: Path | None=None, digest: bytes | None=None, archive_arguments: tuple[str,...]=()) -> None:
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
		archive_arguments : tuple of str, optional
			Extra compile options; when nonempty, use the installed CLI for the archive.
		"""
		if self.closed or self.busy:raise RuntimeError('A native build is already running or the runner is closed.')
		if archive_arguments:
			if not archive:raise ValueError('Extra archive CLI arguments require a Typst archive.')
			self.cli=ArchiveCliBuild(source,output,digest,archive_arguments);self.stopping=False
			try:self.future=self.pool.submit(self.cli.run)
			except Exception:self.cli=None;raise
			return
		self.workspace=tempfile.TemporaryDirectory(prefix='tyx-compile-',ignore_cleanup_errors=True)
		import multiprocessing
		context=multiprocessing.get_context('spawn');receiver,sender=context.Pipe(duplex=False)
		self.receiver=receiver;self.stopping=False
		job=NativeBuildJob(source,output,Path(self.workspace.name),archive,root,digest)
		self.process=context.Process(target=compile_job,args=(job,sender),daemon=True)
		try:self.process.start()
		except Exception:
			receiver.close();sender.close();self.receiver=None;self.process=None;self.workspace.cleanup();self.workspace=None;raise
		sender.close()
		try:self.future=self.pool.submit(collect_build,self.process,self.workspace,receiver)
		except Exception:
			self.process.kill();self.process.join();receiver.close();self.workspace.cleanup()
			self.process=self.receiver=self.workspace=None
			raise

	def poll(self) -> NativeBuildResult | None:
		"""Collect a result without blocking the GUI event loop.

		Returns
		-------
		NativeBuildResult or None
			Completed job status, or no result yet.
		"""
		future=self.future
		if future is None or not future.done():return None
		try:
			result=future.result()
		except Exception as error:result=NativeBuildResult(1,f'Build result failed: {error}')
		if self.stopping:result=NativeBuildResult(130,'Build stopped.')
		if self.stop_timer is not None:self.stop_timer.cancel();self.stop_timer=None
		self.process=self.receiver=self.workspace=self.future=None
		self.cli=None
		self.stopping=False
		return result

	def stop(self) -> None:
		"""Request termination and schedule a single escalation deadline."""
		process,cli,future=self.process,self.cli,self.future
		if (process is None and cli is None) or future is None or future.done() or self.stopping:return
		self.stopping=True
		if cli is not None:cli.stop()
		elif process is not None:
			try:process.terminate()
			except ProcessLookupError:pass

		def force() -> None:
			"""Escalate once if the compiler has not returned."""
			if not future.done():
				if cli is not None:cli.stop(force=True)
				elif process is not None:
					try:process.kill()
					except ProcessLookupError:pass
		timer=Timer(.5,force);timer.daemon=True
		self.stop_timer=timer
		future.add_done_callback(lambda result:timer.cancel())
		timer.start()

	def close(self) -> None:
		"""Stop compilation; the blocking result reader owns final cleanup."""
		if self.closed:return
		self.closed=True;self.stop()
		self.process=self.receiver=self.workspace=self.future=None;self.cli=None
		self.pool.shutdown(wait=False,cancel_futures=False)


def collect_build(process: BaseProcess, workspace: tempfile.TemporaryDirectory[str], receiver: Connection) -> NativeBuildResult:
	"""Block on compiler output and process exit off the Tk thread.

	Parameters
	----------
	process : multiprocessing.process.BaseProcess
		Compiler process owned by the runner.
	workspace : tempfile.TemporaryDirectory
		Extraction workspace to remove after compiler exit.
	receiver : multiprocessing.connection.Connection
		Read end of the child's result pipe.

	Returns
	-------
	NativeBuildResult
		Compiler result, including a diagnostic if it exited without one.
	"""
	result=None
	try:
		try:result=receiver.recv()
		except (EOFError,OSError):pass
	finally:
		receiver.close()
		process.join()
		workspace.cleanup()
	return result or NativeBuildResult(1,f'Compiler process exited without a result (status {process.exitcode}).')
