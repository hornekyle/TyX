"""Windows-compatible archive flushes preserve atomic save safety."""
from __future__ import annotations
import builtins
import errno
from pathlib import Path
from typing import Any
import pytest
import tyx.services.typz as typz
from tests.services.test_typz import make_archive


@pytest.mark.parametrize('save_as',[False,True])
def test_archive_save_rejects_read_only_flush_like_windows(tmp_path: Path,monkeypatch: pytest.MonkeyPatch,save_as: bool) -> None:
	"""Verify archive save rejects read only flush like windows.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	save_as : bool
		Whether to enable save as for this operation.
	"""
	path=tmp_path/'source.typz';original=make_archive(path);project=typz.ArchiveProject(path)
	streams=[];flushed=[];native_fsync=typz.os.fsync
	def tracked_open(file: Any, mode: str='r', *args: Any, **kwargs: Any) -> Any:
		"""Return the tracked open for the archive windows flush.

		Parameters
		----------
		file : object
			Test case file supplied to this regression check.
		mode : str, optional
			Selected operating or presentation mode.
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			The tracked open for the archive windows flush.
		"""
		stream=builtins.open(file,mode,*args,**kwargs);streams.append(stream);return stream
	def windows_fsync(fd: int) -> None:
		"""Return the windows fsync for the archive windows flush.

		Parameters
		----------
		fd : int
			Test case fd supplied to this regression check.
		"""
		matching=[stream for stream in streams if not stream.closed and stream.fileno()==fd]
		if matching and not matching[0].writable():raise OSError(errno.EBADF,'Bad file descriptor')
		flushed.append(fd);native_fsync(fd)
	monkeypatch.setattr(typz,'open',tracked_open,raising=False)
	monkeypatch.setattr(typz.os,'fsync',windows_fsync)
	target=tmp_path/'copy.typz' if save_as else path
	try:
		member=project.root/project.entry
		project.save({member:b'Updated before build'},target if save_as else None)
		assert len(flushed)==1
		with typz.zipfile.ZipFile(target) as archive:
			assert archive.read(project.entry)==b'Updated before build'
			assert archive.read('assets/unopened.bin')==original['assets/unopened.bin']
			assert archive.comment==b'Preserve archive comment'
		assert not list(tmp_path.glob('.tyx-project-*'))
	finally:project.close()


@pytest.mark.parametrize('save_as',[False,True])
def test_flush_failure_preserves_archive_and_unsaved_member_edits(tmp_path: Path,monkeypatch: pytest.MonkeyPatch,save_as: bool) -> None:
	"""Verify flush failure preserves archive and unsaved member edits.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	save_as : bool
		Whether to enable save as for this operation.
	"""
	path=tmp_path/'source.typz';make_archive(path);project=typz.ArchiveProject(path)
	target=tmp_path/'copy.typz' if save_as else path
	if save_as:target.write_bytes(b'Previous destination')
	before=target.read_bytes();digest=project.digest;project.dirty=True
	def failed_fsync(fd: int) -> None:
		"""Return the failed fsync for the archive windows flush.

		Parameters
		----------
		fd : int
			Test case fd supplied to this regression check.
		"""
		raise OSError(errno.EIO,'Disk flush failed')
	monkeypatch.setattr(typz.os,'fsync',failed_fsync)
	try:
		member=project.root/project.entry;old=member.read_bytes()
		with pytest.raises(OSError,match='Disk flush failed'):
			project.save({member:b'Unsaved work'},target if save_as else None)
		assert target.read_bytes()==before and project.digest==digest and project.dirty
		assert project.path==path and member.read_bytes()==old
		assert not list(tmp_path.glob('.tyx-project-*'))
	finally:project.close()
