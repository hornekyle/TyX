"""Validated Typst project archives with isolated files and atomic writeback."""
from __future__ import annotations
from copy import copy
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import tempfile
from typing import Mapping
import tomlkit

if sys.version_info >= (3,14):
	import zipfile
else:
	from backports.zstd import zipfile


class ArchiveChangedError(OSError):
	"""The source archive changed since it was opened or saved."""


def member_path(name: str) -> PurePosixPath:
	"""Validate a portable archive-relative member name.

	Parameters
	----------
	name : str
		ZIP entry name.

	Returns
	-------
	pathlib.PurePosixPath
		Validated relative path.
	"""
	parts=name.rstrip('/').split('/')
	reserved={'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
	if not name or any(part in ('','.','..') or part.endswith(('.', ' ')) or part.split('.')[0].upper() in reserved or any(char in part for char in ':\\<>"|?*') or any(ord(char)<32 for char in part) for part in parts):
		raise ValueError(f'Unsafe archive path: {name!r}')
	return PurePosixPath(*parts)


def entrypoint(data: bytes, names: set[str]) -> str:
	"""Read the required entrypoint without rewriting the manifest.

	Parameters
	----------
	data : bytes
		Original UTF-8 TOML bytes.
	names : set of str
		Archive file names.

	Returns
	-------
	str
		Validated Typst entrypoint.
	"""
	if len(data)>1024*1024:raise ValueError('The project manifest is too large.')
	try:value=tomlkit.parse(data.decode('utf-8-sig'))['project']['entrypoint']
	except (ValueError,KeyError,TypeError) as error:raise ValueError(f'Invalid typst.toml project entrypoint: {error}') from error
	if not isinstance(value,str) or str(member_path(value))!=value or not value.endswith('.typ') or value not in names or value.split('/')[0].casefold()=='.git':
		raise ValueError('typst.toml must declare a project.entrypoint naming an existing .typ file.')
	return str(value)


def validate_members(items: list[zipfile.ZipInfo], max_members: int, max_bytes: int) -> tuple[set[str],set[str]]:
	"""Validate a complete planned archive layout before changing its files.

	Parameters
	----------
	items : list of zipfile.ZipInfo
		File and directory metadata.
	max_members : int
		Maximum number of entries.
	max_bytes : int
		Maximum expanded byte count.

	Returns
	-------
	tuple of set of str
		File names and explicit or implicit directory names.
	"""
	if len(items)>max_members or sum(item.file_size for item in items)>max_bytes:raise ValueError('Project exceeds archive extraction limits.')
	seen=set();files=set();folders=set();spellings={}
	for item in items:
		path_name=member_path(item.filename);key=str(path_name).casefold()
		if key in seen:raise ValueError(f'Duplicate archive path: {item.filename}')
		seen.add(key)
		for component in (path_name,*path_name.parents):
			if str(component)=='.':continue
			spelling=str(component);folded=spelling.casefold()
			if folded in spellings and spellings[folded]!=spelling:raise ValueError('Archive paths have conflicting case spellings.')
			spellings[folded]=spelling
		mode=item.external_attr>>16
		if stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR):raise ValueError('Archive links and special files are not supported.')
		if item.flag_bits&1:raise ValueError('Encrypted project archives are not supported.')
		if item.compress_type not in (0,93):raise ValueError('A .typz project must use Stored or Zstandard compression.')
		if item.is_dir():folders.add(key)
		else:files.add(key)
		folders.update(str(parent).casefold() for parent in path_name.parents if str(parent)!='.')
	if files&folders:raise ValueError('An archive path is both a file and a directory.')
	names={item.filename for item in items if not item.is_dir()}
	directories={str(parent) for item in items for parent in PurePosixPath(item.filename.rstrip('/')).parents if str(parent)!='.'}
	directories.update(item.filename.rstrip('/') for item in items if item.is_dir())
	return names,directories


def git_member(name: str) -> bool:
	"""Identify reserved repository metadata, not .gitignore."""
	return name.split('/')[0].casefold()=='.git'


def git_inventory(root: Path) -> list[zipfile.ZipInfo]:
	"""Collect current repository files without following links."""
	base=root/'.git'
	if not base.exists():return []
	if base.is_symlink() or not base.is_dir():raise ValueError('Invalid embedded Git directory.')
	items=[]
	for path in sorted(base.rglob('*')):
		if path.is_symlink() or not (path.is_file() or path.is_dir()):raise ValueError('Unsafe embedded Git member.')
		if path.is_dir():continue
		name=path.relative_to(root).as_posix();member_path(name)
		info=zipfile.ZipInfo(name);info.file_size=path.stat().st_size;items.append(info)
	return items


class ArchiveProject:
	"""Own one extracted project until its application closes.

	Parameters
	----------
	path : pathlib.Path
		Original .typz archive.
	"""
	MAX_ARCHIVE_BYTES=1024*1024*1024
	MAX_EXPANDED_BYTES=512*1024*1024
	MAX_MEMBERS=20000

	def __init__(self, path: Path) -> None:
		"""Initialize the archive project.

		Parameters
		----------
		path : Path
			Filesystem path of the file or directory being processed.
		"""
		self.path=path.resolve();self.directory=tempfile.TemporaryDirectory(prefix='tyx-project-')
		self.root=Path(self.directory.name).resolve();self.closed=False;self.dirty=False
		try:
			if self.path.stat().st_size>self.MAX_ARCHIVE_BYTES:raise ValueError('Project archive exceeds 1 GiB.')
			self.digest=self.fingerprint();self.members=[]
			with zipfile.ZipFile(self.path) as archive:
				items=archive.infolist()
				self.names,self.folders=validate_members(items,self.MAX_MEMBERS,self.MAX_EXPANDED_BYTES)
				if 'typst.toml' not in self.names:raise ValueError('Project archive has no root typst.toml manifest.')
				if archive.getinfo('typst.toml').file_size>1024*1024:raise ValueError('The project manifest is too large.')
				self.entry=entrypoint(archive.read('typst.toml'),self.names)
				for item in items:
					destination=self.root.joinpath(*member_path(item.filename).parts)
					if item.is_dir():destination.mkdir(parents=True,exist_ok=True)
					else:
						destination.parent.mkdir(parents=True,exist_ok=True)
						with archive.open(item) as source,destination.open('wb') as output:shutil.copyfileobj(source,output,1024*1024)
					self.members.append(copy(item))
				self.comment=archive.comment
			if self.fingerprint()!=self.digest:raise ArchiveChangedError('The archive changed while opening. Please try again.')
			from tyx.services.typz_members import ArchiveChanges
			self.changes=ArchiveChanges(self)
			self.names={n for n in self.names if not git_member(n)}
			self.folders={n for n in self.folders if not git_member(n)}
			self.members=[i for i in self.members if not git_member(i.filename)]
		except Exception:
			self.close();raise

	@classmethod
	def create(cls, path: Path) -> ArchiveProject:
		"""Create a minimal project without replacing an existing file.

		Parameters
		----------
		path : pathlib.Path
			New archive filename.

		Returns
		-------
		ArchiveProject
			Opened project with an empty main.typ entrypoint.
		"""
		path=path.resolve()
		if path.exists():raise FileExistsError('Choose a new filename; an archive already exists there.')
		fd,name=tempfile.mkstemp(prefix='.tyx-new-',suffix='.typz',dir=path.parent);os.close(fd)
		try:
			with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_STORED) as archive:
				archive.writestr('typst.toml','[project]\nentrypoint = "main.typ"\n')
				archive.writestr('main.typ','')
			# Exclusive creation prevents a newly appeared file from being overwritten.
			with open(name,'rb') as source,path.open('xb') as output:
				try:shutil.copyfileobj(source,output);output.flush();os.fsync(output.fileno())
				except Exception:output.close();path.unlink(missing_ok=True);raise
		finally:Path(name).unlink(missing_ok=True)
		return cls(path)

	def fingerprint(self) -> bytes:
		"""Return a bounded-memory digest of the original archive.

		Returns
		-------
		bytes
			SHA-256 content fingerprint.
		"""
		digest=hashlib.sha256()
		with self.path.open('rb') as source:
			for block in iter(lambda:source.read(1024*1024),b''):digest.update(block)
		return digest.digest()

	def contains(self, path: Path) -> bool:
		"""Identify an existing member by its extracted path.

		Parameters
		----------
		path : pathlib.Path
			Candidate filesystem path.

		Returns
		-------
		bool
			Whether the path names an archive file.
		"""
		return path.is_relative_to(self.root) and path.relative_to(self.root).as_posix() in self.names

	def save(self, overrides: Mapping[Path,bytes], destination: Path | None=None) -> None:
		"""Replace the archive, preserving all member contents and unknown metadata.

		Parameters
		----------
		overrides : mapping of pathlib.Path to bytes
			Edited member contents captured by the UI.
		destination : pathlib.Path, optional
			Save As target; omitted to update the original archive.
		"""
		target=(destination or self.path).resolve()
		if target.is_relative_to(self.root):raise ValueError('Save the archive outside its extracted working directory.')
		if target==self.path:
			try:changed=self.fingerprint()!=self.digest
			except FileNotFoundError:changed=True
			if changed:raise ArchiveChangedError('The archive changed or was removed. Your edits are retained; use Save As to preserve a separate copy.')
		for path in overrides:
			if not self.contains(path):raise ValueError('Cannot save a file outside this archive.')
		manifest=self.root/'typst.toml'
		new_entry=entrypoint(overrides.get(manifest,manifest.read_bytes()),self.names)
		planned=[]
		for item in self.members + git_inventory(self.root):
			info=copy(item);path=self.root/info.filename
			info.file_size=len(overrides[path]) if path in overrides else 0 if item.is_dir() else path.stat().st_size
			planned.append(info)
		validate_members(planned,self.MAX_MEMBERS,self.MAX_EXPANDED_BYTES)
		fd,name=tempfile.mkstemp(prefix='.tyx-project-',suffix='.typz',dir=target.parent);os.close(fd)
		try:
			with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_STORED) as archive:
				archive.comment=self.comment
				for original in planned:
					info=copy(original);info.compress_type=zipfile.ZIP_STORED
					path=self.root.joinpath(*member_path(info.filename).parts)
					with archive.open(info,'w') as output:
						if path in overrides:output.write(overrides[path])
						elif not original.is_dir():
							with path.open('rb') as source:shutil.copyfileobj(source,output,1024*1024)
			# Windows flushes require write access, even after ZIP output is closed.
			with open(name,'r+b') as stream:os.fsync(stream.fileno())
			if target==self.path and self.fingerprint()!=self.digest:raise ArchiveChangedError('The archive changed during save. Your edits are retained.')
			if target.exists():os.chmod(name,target.stat().st_mode)
			os.replace(name,target)
		finally:Path(name).unlink(missing_ok=True)
		self.path=target;self.entry=new_entry;self.digest=self.fingerprint();self.members=[i for i in planned if not git_member(i.filename)]
		for path,data in overrides.items():path.write_bytes(data)
		self.dirty=False

	def close(self) -> None:
		"""Release extracted files after views and background consumers close."""
		if not self.closed:self.closed=True;self.directory.cleanup()
