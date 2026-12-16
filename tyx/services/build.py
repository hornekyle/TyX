"""Configurable shell builds with output collection outside the Tk thread."""
from __future__ import annotations
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.document import Document
	import pathlib
	import tyx.core.document


from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shlex
import re
import signal
import subprocess
import codecs
import locale
from queue import SimpleQueue, Empty
from threading import Timer


def working_directory(directory: str | Path, document: Document, *, validate: bool=True) -> Path:
	"""Resolve the build directory relative to the active document.

	Resolve Build's directory relative to this file, or cwd for an unsaved
	file.

	Parameters
	----------
	directory : str or pathlib.Path
		Directory resolved relative to the document when not absolute.
	document : Document
		Document supplying canonical source and its syntax index.
	validate : bool, optional
		Require the resolved working directory to exist. Defaults to
		``True``.

	Returns
	-------
	pathlib.Path
		Resolved build directory.
	"""
	destination = Path(os.path.expandvars(directory or '.')).expanduser()
	if not destination.is_absolute():
		destination = (document.path.resolve().parent if document.path else Path.cwd()) / destination
	destination = destination.resolve()
	if validate and not destination.is_dir():
		raise ValueError(f"Build directory does not exist: {destination}")
	return destination


def build_spec(command: str, directory: str, document: tyx.core.document.Document) -> tuple[str, pathlib.Path]:
	"""Resolve the build command and working directory for a document.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	directory : str
		Directory used to resolve or store the operation files.
	document : tyx.core.document.Document
		Source document or shared document model.

	Returns
	-------
	tuple[str, pathlib.Path]
		Collected values in the order and structure defined by this
		operation.
	"""
	if document.path is None:
		raise ValueError("Save the active document before building.")
	if not command.strip():
		raise ValueError("Set a build command in Preferences first.")
	path = document.path.resolve()
	quote = (lambda value: subprocess.list2cmdline([str(value)])) if os.name == 'nt' else (lambda value: shlex.quote(str(value)))
	values = {"file": path, "name": path.name, "stem": path.stem, "directory": path.parent}
	command = re.sub(r"\{(file|name|stem|directory)\}",lambda match: quote(values[match[1]]),command)
	return command, working_directory(directory, document)


class BuildRunner:
	def __init__(self, *, retain_output: bool=True) -> None:
		"""Initialize the build runner.

		Parameters
		----------
		retain_output : bool, optional
			Whether to enable retain output for this operation.
		"""
		self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="build-output")
		self.process = self.future = None
		self.chunks = SimpleQueue()
		self.retain_output = retain_output
		self.closed = False
		self.stop_timer = None
		self.notify_output: Callable[[], None] | None = None

	def start(self, command: str, directory: pathlib.Path|str) -> None:
		"""Launch a build subprocess and begin collecting its output.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.
		directory : pathlib.Path | str
			Directory used to resolve or store the operation files.
		"""
		if self.closed: raise ValueError("Build runner is closed.")
		if self.future is not None:
			raise ValueError("A build is already running.")
		self.chunks = SimpleQueue()
		environment = os.environ.copy()
		environment.setdefault('PYTHONUNBUFFERED','1')
		self.process = subprocess.Popen(command, cwd=directory, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0, env=environment, start_new_session=os.name != 'nt')
		try:self.future = self.pool.submit(self.read_output,self.process)
		except Exception:
			# A failed worker submission must not leave a detached build running.
			process=self.process
			try:
				os.killpg(process.pid,signal.SIGKILL) if os.name!='nt' else process.kill()
				process.wait(timeout=2)
			finally:
				process.stdout.close();self.process=None
			raise

	def read_output(self,process: subprocess.Popen) -> str:
		"""Read build output on the worker side without blocking the UI.

		Parameters
		----------
		process : subprocess.Popen
			Subprocess being monitored, read or terminated.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		decoder = codecs.getincrementaldecoder(locale.getpreferredencoding(False))(errors='replace')
		output = []
		try:
			while True:
				data = os.read(process.stdout.fileno(),4096)
				if not data: break
				chunk = decoder.decode(data)
				if self.retain_output: output.append(chunk)
				self.emit(chunk)
			chunk = decoder.decode(b'',final=True)
			if self.retain_output: output.append(chunk)
			self.emit(chunk)
		except OSError as error:
			chunk = f'\nError reading build output: {error}\n'
			if self.retain_output: output.append(chunk)
			self.emit(chunk)
		finally:
			process.stdout.close()
			process.wait()
		return ''.join(output)

	def emit(self, chunk: str) -> None:
		"""Publish nonempty output and signal the waiting consumer."""
		if not chunk:return
		self.chunks.put(chunk)
		if self.notify_output is not None:self.notify_output()

	def drain(self) -> str:
		"""Collect buffered build output that is ready for display.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		chunks = []
		while True:
			try: chunks.append(self.chunks.get_nowait())
			except Empty: break
		return ''.join(chunks)

	def poll(self) -> tuple[int, str] | None:
		"""Return newly available output and process completion state.

		Returns
		-------
		tuple[int, str] | None
			Newly available output and process completion state.
		"""
		if self.future is None or not self.future.done():
			return None
		try:
			output = self.future.result()
			return self.process.returncode, output
		except Exception as error:
			self.stop()
			message = f'\nBuild output failed: {error}\n'
			self.emit(message)
			return -1, message
		finally:
			if self.stop_timer is not None:self.stop_timer.cancel();self.stop_timer=None
			self.process = self.future = None

	def stop(self) -> None:
		"""Terminate the running build, escalating if it does not exit."""
		if self.process is not None and self.future is not None and not self.future.done():
			try:
				os.killpg(self.process.pid, signal.SIGTERM) if os.name != 'nt' else self.process.terminate()
			except ProcessLookupError:pass
			except OSError as error:self.emit(f'\nCannot stop build: {error}\n')
			if self.stop_timer is None:
				# Keep Tk responsive, but do not leave an ignoring child holding stdout.
				process,future=self.process,self.future
				def force() -> None:
					"""Kill the build subprocess if graceful termination has not completed."""
					if future.done():return
					try:
						if os.name!='nt':os.killpg(process.pid,signal.SIGKILL)
						elif process.poll() is None:process.kill()
					except ProcessLookupError:pass
					except OSError as error:self.emit(f'\nCannot force-stop build: {error}\n')
				self.stop_timer=Timer(1.0,force);self.stop_timer.daemon=True;self.stop_timer.start()

	def close(self) -> None:
		"""Close the build runner and release its resources."""
		if self.closed: return
		self.closed = True
		self.stop()
		self.pool.shutdown(wait=False, cancel_futures=True)
