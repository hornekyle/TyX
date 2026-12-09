"""Read stable disk snapshots and observe external file changes."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DiskSnapshot:
	path: Path
	data: bytes | None = None
	signature: tuple = ()
	error: str = ''
	missing: bool = False

	@property
	def text(self) -> str:
		"""Decode the observed disk bytes using the captured encoding.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.data.decode('utf-8-sig').replace('\r\n','\n')

def signature(path: Path) -> tuple[int, ...]:
	"""Return the file metadata used to detect external changes.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	tuple[int, ...]
		File revision signature, or None when the file cannot be observed.
	"""
	stat=path.stat()
	return stat.st_mtime_ns,stat.st_size,stat.st_ctime_ns,stat.st_ino,stat.st_dev

def read_snapshot(path: Path) -> DiskSnapshot:
	"""Read a stable disk snapshot without retaining an open file handle.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	DiskSnapshot
		Value produced by the requested operation.
	"""
	path=Path(path)
	try:
		before=signature(path);data=path.read_bytes();after=signature(path)
		if before!=after:return DiskSnapshot(path,error='File changed while reading; try again.')
		data.decode('utf-8-sig')
		return DiskSnapshot(path,data,after)
	except FileNotFoundError:return DiskSnapshot(path,missing=True)
	except (OSError,UnicodeError,ValueError) as error:return DiskSnapshot(path,error=str(error))

class FileObserver:
	"""Keep only metadata between scans; unchanged files are not read again."""
	def __init__(self) -> None:
		"""Initialize the file observer."""
		self.stamps = {}; self.failures = {}

	def scan(self,paths: set[Path]) -> list[DiskSnapshot]:
		"""Check watched files and return stable changed snapshots.

		Parameters
		----------
		paths : set[Path]
			Resolved file locations used by the operation.

		Returns
		-------
		list[DiskSnapshot]
			Collected values in the order and structure defined by this
			operation.
		"""
		self.stamps={path:stamp for path,stamp in self.stamps.items() if path in paths}
		self.failures={path:error for path,error in self.failures.items() if path in paths}
		changes=[]
		for path in paths:
			try:stamp=signature(path)
			except FileNotFoundError:stamp=('missing',)
			except (OSError,ValueError):stamp=None
			if stamp is not None and self.stamps.get(path)==stamp:continue
			snapshot=read_snapshot(path)
			if snapshot.missing:self.stamps[path]=('missing',)
			elif snapshot.data is not None:self.stamps[path]=snapshot.signature
			# Failed reads are retried: permissions can change without a useful stamp.
			if snapshot.error:
				if self.failures.get(path)==snapshot.error:continue
				self.failures[path]=snapshot.error
			else:self.failures.pop(path,None)
			changes.append(snapshot)
		return changes

