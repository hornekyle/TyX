"""Archive validation, compression, root resolution and atomic round trips."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.services.typz import ArchiveProject, ArchiveChangedError, zipfile
from tyx.core.document import Document
from tyx.core.project import ProjectIndex
from tyx.services.compilation import compile_source


def make_archive(path: Path, *, compressed: bool=False, members: dict[str,bytes] | None=None) -> dict[str,bytes]:
	values={'typst.toml':b'# Keep this comment\n[project]\nentrypoint = "chapters/main.typ"\n\n[tool.other]\nvalue = 42\n','chapters/main.typ':b'#include "/shared.typ"\n$x^2$\n','shared.typ':b'= Shared heading\n','assets/unopened.bin':bytes(range(256)),'notes.md':b'# Notes\n'}
	if members is not None:values=members
	with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_ZSTANDARD if compressed else zipfile.ZIP_STORED) as archive:
		archive.comment=b'Preserve archive comment'
		for name,data in values.items():archive.writestr(name,data)
	return values


@pytest.mark.parametrize('compressed',[False,True])
def test_archive_open_render_and_save_preserve_other_members(tmp_path: Path,compressed: bool) -> None:
	path=tmp_path/'sample.typz';original=make_archive(path,compressed=compressed)
	project=ArchiveProject(path)
	try:
		entry=project.root/project.entry;document=Document.load(entry);index=ProjectIndex()
		assert len(index.collect(document,{},(),root_directory=project.root))==2 and not index.diagnostics
		assert compile_source(document.text,entry.parent,root_directory=project.root).startswith(b'%PDF-')
		project.save({entry:b'= Changed\n'})
		with zipfile.ZipFile(path) as archive:
			assert archive.comment==b'Preserve archive comment'
			for name,data in original.items():assert archive.read(name)==(b'= Changed\n' if name==project.entry else data)
			assert all(item.compress_type==0 for item in archive.infolist())
		assert entry.read_bytes()==b'= Changed\n'
	finally:project.close()
	assert not project.root.exists()


@pytest.mark.parametrize('name',['../outside.typ','/absolute.typ','C:/drive.typ','a\\b.typ','a/../b.typ','a//b.typ','.. /outside.typ','NUL.typ','a./b.typ'])
def test_archive_rejects_unsafe_members(tmp_path: Path,name: str) -> None:
	path=tmp_path/'bad.typz';make_archive(path,members={name:b'bad'})
	with pytest.raises(ValueError,match='Unsafe'):ArchiveProject(path)


@pytest.mark.parametrize('manifest',[None,b'[project]\nentrypoint="missing.typ"',b'[project]\nentrypoint="../outside.typ"',b'[project]\nentrypoint=42',b'[project]\nentrypoint="main.txt"'])
def test_archive_requires_valid_manifest_and_entrypoint(tmp_path: Path,manifest: bytes | None) -> None:
	path=tmp_path/'bad.typz';values={'main.typ':b'Hello'}
	if manifest is not None:values['typst.toml']=manifest
	make_archive(path,members=values)
	with pytest.raises(ValueError):ArchiveProject(path)


def test_archive_conflict_does_not_overwrite_or_stage_edits(tmp_path: Path) -> None:
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		member=project.root/project.entry;original=member.read_bytes();path.write_bytes(b'Externally replaced')
		with pytest.raises(ArchiveChangedError):project.save({member:b'Local edits'})
		assert path.read_bytes()==b'Externally replaced' and member.read_bytes()==original
		copy=tmp_path/'copy.typz';project.save({member:b'Local edits'},copy)
		with zipfile.ZipFile(copy) as archive:assert archive.read(project.entry)==b'Local edits'
	finally:project.close()


def test_archive_invalid_manifest_edit_retains_original(tmp_path: Path) -> None:
	path=tmp_path/'sample.typz';make_archive(path);original=path.read_bytes();project=ArchiveProject(path)
	try:
		with pytest.raises(ValueError):project.save({project.root/'typst.toml':b'[project]\nentrypoint="missing.typ"'})
		assert path.read_bytes()==original
	finally:project.close()


def test_archive_rejects_links_duplicates_and_expansion_limits(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	path=tmp_path/'bad.typz'
	with zipfile.ZipFile(path,'w') as archive:
		link=zipfile.ZipInfo('linked.typ');link.create_system=3;link.external_attr=0o120777<<16
		archive.writestr(link,'/etc/passwd')
	with pytest.raises(ValueError,match='links'):ArchiveProject(path)
	make_archive(path,members={'A.typ':b'A','a.typ':b'a'})
	with pytest.raises(ValueError,match='Duplicate'):ArchiveProject(path)
	make_archive(path);monkeypatch.setattr(ArchiveProject,'MAX_EXPANDED_BYTES',10)
	with pytest.raises(ValueError,match='limits'):ArchiveProject(path)


def test_archive_include_index_cannot_escape_project(tmp_path: Path) -> None:
	path=tmp_path/'sample.typz';make_archive(path);project=ArchiveProject(path)
	try:
		document=Document('#include "../../outside.typ"',project.root/project.entry)
		index=ProjectIndex();index.collect(document,{},(),root_directory=project.root)
		assert any('escapes the archive' in item for item in index.diagnostics)
	finally:project.close()


def test_archive_rejects_case_conflicting_directories(tmp_path: Path) -> None:
	path=tmp_path/'bad.typz';make_archive(path,members={'Folder/a.typ':b'A','folder/b.typ':b'B'})
	with pytest.raises(ValueError,match='case spellings'):ArchiveProject(path)
