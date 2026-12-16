"""Staged archive membership changes, independent of documents and widgets."""
from __future__ import annotations
from copy import copy
from pathlib import Path, PurePosixPath
import os
import shutil
import stat
import tempfile
import time
from typing import Mapping, TYPE_CHECKING
import tomlkit
from tyx.services.typz import member_path, validate_members, entrypoint, zipfile

if TYPE_CHECKING:
	from tyx.services.typz import ArchiveProject


def metadata(name: str, directory: bool=False, size: int=0) -> zipfile.ZipInfo:
	"""Create portable metadata for a newly added file or folder.

	Parameters
	----------
	name : str
		Archive-relative name.
	directory : bool, optional
		Whether to create a directory entry.
	size : int, optional
		Expanded file size.

	Returns
	-------
	zipfile.ZipInfo
		Stored entry with ordinary file or directory permissions.
	"""
	info=zipfile.ZipInfo(str(member_path(name))+('/' if directory else ''),date_time=time.localtime()[:6])
	info.create_system=3;info.external_attr=((stat.S_IFDIR|0o755) if directory else (stat.S_IFREG|0o644))<<16
	if directory:info.external_attr|=0x10
	info.file_size=size;info.compress_type=zipfile.ZIP_STORED
	return info


class ArchiveChanges:
	"""Apply validated structure changes to a project's private working copy.

	Parameters
	----------
	project : ArchiveProject
		Owning extracted archive.
	"""
	def __init__(self, project: ArchiveProject) -> None:
		"""Initialize the archive changes.

		Parameters
		----------
		project : ArchiveProject
			Project used by this operation.
		"""
		self.project=project

	def items(self) -> list[zipfile.ZipInfo]:
		"""Retain implicit parent folders when their last child is moved.

		Returns
		-------
		list of zipfile.ZipInfo
			Independent metadata with explicit parent directories.
		"""
		items=[copy(item) for item in self.project.members]
		explicit={item.filename.rstrip('/') for item in items if item.is_dir()}
		items.extend(metadata(name,True) for name in sorted(self.project.folders-explicit))
		return items

	def validate(self, items: list[zipfile.ZipInfo]) -> None:
		"""Check limits, portable paths and collisions for a planned layout.

		Parameters
		----------
		items : list of zipfile.ZipInfo
			Complete proposed metadata.
		"""
		if any(item.filename.split('/')[0].casefold()=='.git' for item in items):raise ValueError('Git metadata is reserved.')
		validate_members(items,self.project.MAX_MEMBERS,self.project.MAX_EXPANDED_BYTES)

	def install(self, items: list[zipfile.ZipInfo]) -> None:
		"""Commit metadata only after filesystem changes succeed.

		Parameters
		----------
		items : list of zipfile.ZipInfo
			Previously validated metadata.
		"""
		self.project.names,self.project.folders=validate_members(items,self.project.MAX_MEMBERS,self.project.MAX_EXPANDED_BYTES)
		self.project.members=items;self.project.dirty=True

	def parent(self, name: str) -> str:
		"""Validate a destination whose parent must already exist.

		Parameters
		----------
		name : str
			Proposed file or folder path.

		Returns
		-------
		str
			Canonical member name.
		"""
		value=str(member_path(name));parent=str(PurePosixPath(value).parent)
		if parent!='.' and parent not in self.project.folders:raise ValueError('Choose an existing destination folder.')
		return value

	def add(self, sources: Mapping[str,Path | bytes]) -> None:
		"""Stage external files or new bytes as one collision-checked batch.

		Parameters
		----------
		sources : mapping of str to pathlib.Path or bytes
			Destination member names and their source files or contents.
		"""
		if not sources:return
		items=self.items();values={self.parent(name):source for name,source in sources.items()}
		for name,source in values.items():
			if isinstance(source,Path) and not source.is_file():raise ValueError('Only regular files can be added.')
			size=source.stat().st_size if isinstance(source,Path) else len(source)
			items.append(metadata(name,size=size))
		self.validate(items);moved=[]
		with tempfile.TemporaryDirectory(prefix='tyx-add-') as temporary:
			staging=Path(temporary)
			for number,(name,source) in enumerate(values.items()):
				target=staging/str(number)
				if isinstance(source,Path):
					before=source.stat();shutil.copyfile(source,target)
					after=source.stat()
					if (after.st_mtime_ns,after.st_ctime_ns,after.st_size,after.st_ino)!=(before.st_mtime_ns,before.st_ctime_ns,before.st_size,before.st_ino):raise ValueError('A source file changed while being added; try again.')
				else:target.write_bytes(source)
			try:
				for number,name in enumerate(values):
					target=self.project.root/name
					if target.exists():raise FileExistsError(f'An item already exists: {name}')
					(staging/str(number)).rename(target);moved.append(target)
				self.install(items)
			except Exception:
				for target in moved:target.unlink(missing_ok=True)
				raise

	def mkdir(self, name: str) -> None:
		"""Create an empty folder that survives saving and reopening.

		Parameters
		----------
		name : str
			New archive-relative folder name.
		"""
		name=self.parent(name);items=self.items();items.append(metadata(name,True));self.validate(items)
		path=self.project.root/name;path.mkdir()
		try:self.install(items)
		except Exception:path.rmdir();raise

	def affected(self, name: str) -> set[str]:
		"""Find files belonging to a selected file or folder subtree.

		Parameters
		----------
		name : str
			Existing member or directory.

		Returns
		-------
		set of str
			All file members affected by the operation.
		"""
		name=str(member_path(name))
		if name not in self.project.names and name not in self.project.folders:raise ValueError('This archive item no longer exists.')
		return {item for item in self.project.names if item==name or item.startswith(name+'/')}

	def remove(self, name: str) -> None:
		"""Stage a recursive deletion while protecting required project files.

		Parameters
		----------
		name : str
			Selected file or directory.
		"""
		name=str(member_path(name));self.check_remove(name)
		items=[item for item in self.items() if item.filename.rstrip('/')!=name and not item.filename.startswith(name+'/')]
		self.validate(items);path=self.project.root/name
		with tempfile.TemporaryDirectory(prefix='tyx-delete-',ignore_cleanup_errors=True) as temporary:
			backup=Path(temporary)/'item';path.rename(backup)
			try:self.install(items)
			except Exception:backup.rename(path);raise

	def check_remove(self, name: str) -> None:
		"""Reject deletion of the manifest or current entrypoint subtree.

		Parameters
		----------
		name : str
			Proposed deletion root.
		"""
		affected=self.affected(name)
		if affected&{'typst.toml',self.project.entry}:raise ValueError('The root manifest and current entrypoint cannot be deleted. Choose and save another entrypoint first.')

	def move(self, source: str, destination: str, manifest: bytes | None=None) -> dict[str,str]:
		"""Move a subtree and update the entrypoint without rewriting source.

		Parameters
		----------
		source : str
			Existing file or directory.
		destination : str
			New archive-relative path.
		manifest : bytes, optional
			Current editor contents when the entrypoint's manifest is open.

		Returns
		-------
		dict of str to str
			Old-to-new file paths used to relocate open tabs.
		"""
		source=str(member_path(source));files=self.affected(source);destination=self.parent(destination)
		if source==destination:return {}
		if source=='typst.toml':raise ValueError('The project manifest must remain at the archive root.')
		if destination.startswith(source+'/'):raise ValueError('A folder cannot be moved inside itself.')
		mapping={name:destination+name[len(source):] for name in files};items=[]
		for original in self.items():
			info=copy(original);name=info.filename.rstrip('/')
			if name==source or name.startswith(source+'/'):info.filename=destination+info.filename[len(source):]
			items.append(info)
		self.validate(items)
		manifest_path=self.project.root/'typst.toml';data=manifest_path.read_bytes() if manifest is None else manifest
		old_entry=entrypoint(data,self.project.names);new_entry=mapping.get(old_entry,old_entry)
		updated=None
		if new_entry!=old_entry:
			value=tomlkit.parse(data.decode('utf-8-sig'));value['project']['entrypoint']=new_entry
			updated=(('\ufeff' if data.startswith(b'\xef\xbb\xbf') else '')+tomlkit.dumps(value)).encode('utf-8')
		new_names={item.filename for item in items if not item.is_dir()}
		entrypoint(updated if updated is not None else data,new_names)
		if updated is not None:
			for item in items:
				if item.filename=='typst.toml':item.file_size=len(updated)
		self.validate(items)
		old=self.project.root/source;new=self.project.root/destination
		if new.exists():raise FileExistsError(f'An item already exists: {destination}')
		fd,temp=tempfile.mkstemp(prefix='.tyx-manifest-',dir=self.project.root);os.close(fd)
		try:
			if updated is not None:Path(temp).write_bytes(updated)
			old.rename(new)
			try:
				if updated is not None:os.replace(temp,manifest_path)
			except Exception:new.rename(old);raise
			self.install(items);self.project.entry=new_entry
		finally:Path(temp).unlink(missing_ok=True)
		return mapping
