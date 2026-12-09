"""Verify disk snapshots and merges preserve every source version.

Disk snapshots, conflict detection and three-way merging preserve all
versions.
"""
from __future__ import annotations
from typing import Any


from pathlib import Path
import pytest
from tyx.services.file_observer import FileObserver, read_snapshot
from tyx.core.merge import merge_text, has_conflicts
from tyx.core.document import DiskBaseline, Document, ExternalFileChangedError


def test_observer_reads_only_changed_files_and_handles_atomic_replace(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify observer reads only changed files and handles atomic replace.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'a.typ';path.write_text('one')
	observer=FileObserver();assert observer.scan({path})[0].text=='one'
	original=Path.read_bytes
	def unexpected(*args: Any) -> None:
		"""Return the unexpected for the external files.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		"""
		raise AssertionError('Read unchanged file')
	monkeypatch.setattr(Path,'read_bytes',unexpected);assert observer.scan({path})==[]
	monkeypatch.setattr(Path,'read_bytes',original)
	other=tmp_path/'tmp';other.write_text('two');other.replace(path)
	assert observer.scan({path})[0].text=='two'
	path.unlink();assert observer.scan({path})[0].missing
	assert observer.scan({path})==[]
	path.write_bytes(b'\xff');assert observer.scan({path})[0].error
	assert observer.scan({path})==[]
	path.write_text('restored');assert observer.scan({path})[0].text=='restored'
	observer.scan(set());assert not observer.stamps and not observer.failures


@pytest.mark.parametrize('base,mine,disk,expected',[
	('a\nb\nc\n','A\nb\nc\n','a\nb\nC\n','A\nb\nC\n'),
	('a\nb\n','A\nb\n','a\nB\n','A\nB\n'),
	('a\n','a\n','b\n','b\n'),('a','b','a','b'),('a','b','b','b'),
	('a\nb\nc','a\nc','a\nb\nC','a\nC'),
	('a\nb\n','new\na\nb\n','a\nb\nlast\n','new\na\nb\nlast\n'),
	('','','a','a'),
])
def test_merge_independent_edits(base: Any,mine: Any,disk: Any,expected: Any) -> None:
	"""Verify merge independent edits.

	Parameters
	----------
	base : object
		Test case base supplied to this regression check.
	mine : object
		Test case mine supplied to this regression check.
	disk : object
		Test case disk supplied to this regression check.
	expected : object
		Test case expected supplied to this regression check.
	"""
	assert merge_text(base,mine,disk)==(expected,0)


def test_conflicts_retain_both_versions_and_the_baseline() -> None:
	"""Verify conflicts retain both versions and the baseline."""
	merged,count=merge_text('old\nkeep\n','mine\nkeep\n','disk\nkeep\n')
	assert count==1 and has_conflicts(merged)
	assert all(value in merged for value in ('mine\n','disk\n','old\n'))
	assert merged.endswith('keep\n')


def test_reload_and_merge_are_undoable_preserve_disk_encoding_and_guard_save(tmp_path: Path) -> None:
	"""Verify reload and merge are undoable preserve disk encoding and guard save.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'a.typ';path.write_bytes(b'base\r\nsecond\r\n')
	doc=Document.load(path);doc.replace(0,4,'mine')
	data=b'\xef\xbb\xbfbase\r\nchanged\r\n';path.write_bytes(data)
	doc.use_disk_version(data,'mine\nchanged\n')
	assert doc.dirty and doc.original_bytes==data and doc.bom and doc.newline=='\r\n'
	doc.save();assert path.read_bytes()==b'\xef\xbb\xbfmine\r\nchanged\r\n'
	doc.use_disk_version(b'disk\n');assert doc.text=='disk\n' and not doc.dirty
	doc.undo(0);assert doc.text=='mine\nchanged\n' and doc.dirty


def test_deleted_original_cannot_be_silently_recreated(tmp_path: Path) -> None:
	"""Verify deleted original cannot be silently recreated.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'a.typ';path.write_text('base');doc=Document.load(path);path.unlink()
	with pytest.raises(ExternalFileChangedError):doc.save()
	doc.save(baseline=DiskBaseline(None));assert path.read_text()=='base'
	path.write_text('new external content')
	with pytest.raises(ExternalFileChangedError):doc.save(baseline=DiskBaseline(None))


def test_save_checks_disk_again_before_atomic_replacement(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify save checks disk again before atomic replacement.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tyx.core.document as module
	path=tmp_path/'a.typ';path.write_text('base');doc=Document.load(path);doc.replace(0,4,'mine')
	fsync=module.os.fsync
	def raced(fd: Any) -> None:
		"""Return the raced for the external files.

		Parameters
		----------
		fd : object
			Test case fd supplied to this regression check.
		"""
		fsync(fd);path.write_text('other writer')
	monkeypatch.setattr(module.os,'fsync',raced)
	with pytest.raises(ExternalFileChangedError):doc.save()
	assert path.read_text()=='other writer'
	assert not list(tmp_path.glob('.tyx-*'))
