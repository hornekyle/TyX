"""Creation and transactional archive membership changes."""
from __future__ import annotations
from pathlib import Path
import pytest
from tests.services.test_typz import make_archive
from tyx.services.typz import ArchiveProject, ArchiveChangedError, zipfile


def test_create_project_and_stage_files_and_empty_folders(tmp_path: Path) -> None:
	"""Verify create project and stage files and empty folders.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'new.typz';project=ArchiveProject.create(path)
	try:
		assert project.entry=='main.typ' and not project.dirty
		before=path.read_bytes();project.changes.mkdir('images');project.changes.mkdir('empty')
		source=tmp_path/'data.bin';source.write_bytes(bytes(range(256)))
		project.changes.add({'images/data.bin':source,'notes.typ':b'= Notes\n'})
		assert project.dirty and path.read_bytes()==before
		project.save({});assert not project.dirty
		with zipfile.ZipFile(path) as archive:
			assert archive.read('images/data.bin')==source.read_bytes()
			assert 'empty/' in archive.namelist() and archive.read('notes.typ')==b'= Notes\n'
	finally:project.close()
	with pytest.raises(FileExistsError):ArchiveProject.create(path)
	reopened=ArchiveProject(path)
	try:assert reopened.folders=={'empty','images'}
	finally:reopened.close()


def test_move_entrypoint_folder_preserves_manifest_settings(tmp_path: Path) -> None:
	"""Verify move entrypoint folder preserves manifest settings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		before=path.read_bytes();mapping=project.changes.move('chapters','drafts')
		assert mapping=={'chapters/main.typ':'drafts/main.typ'}
		assert project.entry=='drafts/main.typ' and not (project.root/'chapters').exists()
		manifest=(project.root/'typst.toml').read_text()
		assert '# Keep this comment' in manifest and 'value = 42' in manifest and 'drafts/main.typ' in manifest
		assert project.dirty and path.read_bytes()==before
		project.save({})
		with zipfile.ZipFile(path) as archive:
			assert 'drafts/main.typ' in archive.namelist() and 'chapters/main.typ' not in archive.namelist()
	finally:project.close()


def test_move_and_recursive_delete_retain_empty_parent_folders(tmp_path: Path) -> None:
	"""Verify move and recursive delete retain empty parent folders.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		project.changes.mkdir('target');project.changes.move('assets/unopened.bin','target/unopened.bin')
		assert 'assets' in project.folders and (project.root/'assets').is_dir()
		project.changes.mkdir('target/nested');project.changes.add({'target/nested/new.typ':b'New'})
		project.changes.remove('target');assert not any(name.startswith('target') for name in project.names|project.folders)
		project.save({})
		with zipfile.ZipFile(path) as archive:assert 'assets/' in archive.namelist() and 'target/' not in archive.namelist()
	finally:project.close()


@pytest.mark.parametrize('source,destination',[('chapters','chapters/nested'),('shared.typ','notes.md'),('shared.typ','../outside.typ'),('typst.toml','other.toml')])
def test_invalid_move_retains_layout_and_original_archive(tmp_path: Path,source: str,destination: str) -> None:
	"""Verify invalid move retains layout and original archive.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	source : str
		Source text or source resource consumed by the operation.
	destination : str
		Test case destination supplied to this regression check.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		names=project.names.copy();before=path.read_bytes()
		with pytest.raises((ValueError,FileExistsError)):project.changes.move(source,destination)
		assert project.names==names and path.read_bytes()==before and not project.dirty
		assert all((project.root/name).is_file() for name in names)
	finally:project.close()


@pytest.mark.parametrize('name',['typst.toml','chapters/main.typ','chapters'])
def test_required_files_and_entrypoint_subtree_cannot_be_deleted(tmp_path: Path,name: str) -> None:
	"""Verify required files and entrypoint subtree cannot be deleted.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	name : str
		Name of the requested item, field or resource.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		with pytest.raises(ValueError,match='cannot be deleted'):project.changes.remove(name)
		assert not project.dirty and project.entry in project.names
	finally:project.close()


def test_batch_add_rejects_collisions_and_over_limit_before_writing(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify batch add rejects collisions and over limit before writing.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		with pytest.raises(ValueError):project.changes.add({'good.typ':b'Good','SHARED.typ':b'Collision'})
		assert not (project.root/'good.typ').exists() and not project.dirty
		monkeypatch.setattr(project,'MAX_EXPANDED_BYTES',1)
		with pytest.raises(ValueError,match='limits'):project.changes.add({'good.typ':b'Good'})
		assert not (project.root/'good.typ').exists()
	finally:project.close()


def test_move_uses_unsaved_manifest_bytes_and_preserves_comments(tmp_path: Path) -> None:
	"""Verify move uses unsaved manifest bytes and preserves comments.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		data=(project.root/'typst.toml').read_bytes()+b'\n# Unsaved metadata\nextra = "keep"\n'
		project.changes.move('chapters/main.typ','main.typ',data)
		manifest=(project.root/'typst.toml').read_bytes()
		assert b'Unsaved metadata' in manifest and b'extra = "keep"' in manifest
		assert project.entry=='main.typ' and 'chapters' in project.folders
	finally:project.close()


def test_structure_conflict_preserves_pending_changes_for_save_as(tmp_path: Path) -> None:
	"""Verify structure conflict preserves pending changes for save as.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		project.changes.mkdir('new');project.changes.remove('notes.md');path.write_bytes(b'external')
		with pytest.raises(ArchiveChangedError):project.save({})
		assert project.dirty and 'new' in project.folders and 'notes.md' not in project.names
		copy=tmp_path/'copy.typz';project.save({},copy)
		with zipfile.ZipFile(copy) as archive:assert 'new/' in archive.namelist() and 'notes.md' not in archive.namelist()
		assert path.read_bytes()==b'external' and not project.dirty
	finally:project.close()


def test_implicit_parent_of_an_empty_directory_can_be_modified(tmp_path: Path) -> None:
	"""Handle edits to the test implicit parent of an empty directory can be.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.typz';make_archive(path)
	with zipfile.ZipFile(path,'a') as archive:archive.writestr('outer/empty/','')
	project=ArchiveProject(path)
	try:
		assert 'outer' in project.folders
		project.changes.add({'outer/notes.typ':b'New'})
		assert 'outer/notes.typ' in project.names
	finally:project.close()


def test_manifest_write_failure_rolls_back_entrypoint_move(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify manifest write failure rolls back entrypoint move.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import typz_members
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		before=(project.root/'typst.toml').read_bytes()
		def fail(source: object,destination: object) -> None:
			"""Raise the failure required by this regression case.

			Parameters
			----------
			source : object
				Source text or source resource consumed by the operation.
			destination : object
				Test case destination supplied to this regression check.
			"""
			raise OSError('Simulated replacement failure')
		monkeypatch.setattr(typz_members.os,'replace',fail)
		with pytest.raises(OSError):project.changes.move('chapters/main.typ','main.typ')
		assert (project.root/'chapters/main.typ').is_file() and not (project.root/'main.typ').exists()
		assert (project.root/'typst.toml').read_bytes()==before and not project.dirty
	finally:project.close()


def test_import_copy_failure_leaves_no_partial_members(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify import copy failure leaves no partial members.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import typz_members
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	one=tmp_path/'one.txt';one.write_text('One');two=tmp_path/'two.txt';two.write_text('Two')
	copy=typz_members.shutil.copyfile
	def copy_or_fail(source: Path,destination: Path) -> object:
		"""Copy the or fail.

		Parameters
		----------
		source : Path
			Source text or source resource consumed by the operation.
		destination : Path
			Test case destination supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if source==two:raise OSError('Simulated copy failure')
		return copy(source,destination)
	try:
		monkeypatch.setattr(typz_members.shutil,'copyfile',copy_or_fail)
		with pytest.raises(OSError):project.changes.add({'one.txt':one,'two.txt':two})
		assert 'one.txt' not in project.names and not (project.root/'one.txt').exists() and not project.dirty
	finally:project.close()
