"""Display an optional splash process during editor initialization.

An optional, short-lived splash process, independent of editor
initialization.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import io
	import types


import json
from pathlib import Path
import subprocess
import sys
from threading import Thread, Event


WORKER="import sys;sys.path.insert(0,sys.argv[1]);from tyx.splash_window import main;main()"


class SplashProcess:
	"""Send milestones without creating a second Tk interpreter in the editor."""
	def __init__(self) -> None:
		"""Initialize the splash process."""
		self.process = None; self.closed = False
		self._bounds = None; self._placement_ready = Event()

	def __enter__(self) -> SplashProcess:
		"""Return this instance for context-managed resource use.

		Returns
		-------
		SplashProcess
			This instance for context-managed resource use.
		"""
		try:
			python=Path(sys.executable)
			if sys.platform=='win32' and python.name.lower()=='pythonw.exe' and python.with_name('python.exe').is_file():
				python=python.with_name('python.exe')
			self.process=subprocess.Popen([str(python),'-c',WORKER,str(Path(__file__).parents[3])],
				stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
				text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0) if sys.platform=='win32' else 0)
			if getattr(self.process,'stdout',None) is not None:
				Thread(target=self.read_placement,args=(self.process.stdout,),name='splash placement',daemon=True).start()
			else:self._placement_ready.set()
		except (OSError,ValueError):pass
		return self

	def progress(self,value: int,message: str) -> None:
		"""Progress the splash process.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		message : str
			User-facing or diagnostic message for the operation.
		"""
		self.send([max(0,min(100,int(value))),str(message)[:100]])

	def read_placement(self,stream: io.StringIO|io.TextIOWrapper) -> None:
		"""Receive the one placement chosen before the splash is first mapped.

		Parameters
		----------
		stream : file-like object
			Readable text stream connected to the parent or child process.
		"""
		try:
			bounds=json.loads(stream.readline())
			if isinstance(bounds,list) and len(bounds)==4 and all(type(item) is int and abs(item)<2**30 for item in bounds) and bounds[2]>1 and bounds[3]>1:
				self._bounds=tuple(bounds)
		except (OSError,ValueError,TypeError):pass
		finally:self._placement_ready.set()

	def placement(self,timeout: int=1) -> tuple[int, ...] | None:
		"""Return the placement for the splash process.

		Parameters
		----------
		timeout : int, optional
			Maximum wait duration for the operation.

		Returns
		-------
		tuple[int, ...] | None
			The placement for the splash process.
		"""
		if self.process is None:return None
		if not self._placement_ready.wait(timeout):
			# A late splash must not appear after the editor has already been placed.
			self.close();return None
		if self._bounds is None:self.close()
		return self._bounds

	def send(self,message: list[int | str]) -> None:
		"""Send the splash process.

		Parameters
		----------
		message : list[int | str]
			User-facing or diagnostic message for the operation.
		"""
		if self.closed or self.process is None or self.process.poll() is not None:return
		try:
			self.process.stdin.write(json.dumps(message)+'\n')
			self.process.stdin.flush()
		except (OSError,ValueError):self.close()

	def close(self) -> None:
		"""Close the splash process and release its resources."""
		if self.closed:return
		self.closed=True
		if self.process is None:return
		try:self.process.stdin.close()
		except (OSError,ValueError):pass
		# Never hold up the first editable frame waiting for an auxiliary window.
		Thread(target=self.reap,args=(self.process,),name='splash cleanup',daemon=True).start()

	@staticmethod
	def reap(process: subprocess.Popen|types.SimpleNamespace) -> None:
		"""Collect the exited splash process without blocking the editor.

		Parameters
		----------
		process : subprocess.Popen | types.SimpleNamespace
			Subprocess being monitored, read or terminated.
		"""
		try:process.wait(timeout=2)
		except subprocess.TimeoutExpired:
			try:
				process.terminate();process.wait(timeout=1)
			except subprocess.TimeoutExpired:process.kill();process.wait()
			except OSError:pass
		finally:
			stream=getattr(process,'stdout',None)
			if stream is not None:stream.close()

	def __exit__(self,*error: None) -> None:
		"""Release resources when leaving the managed context.

		Parameters
		----------
		*error : tuple, optional
			Additional positional values supplied by the caller.
		"""
		self.close()
