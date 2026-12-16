"""Archive file actions and relocation of live document sessions."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING
from tyx.ui.dialogs import files
from tyx.ui.dialogs.prompts import messagebox, simpledialog

if TYPE_CHECKING:
	from tyx.ui.controllers.archives import ArchiveController
	from tyx.services.typz import ArchiveProject


class ArchiveMembers:
	"""Keep staged archive operations consistent with open tabs and previews.

	Parameters
	----------
	archives : ArchiveController
		Project owner and persistence coordinator.
	"""
	def __init__(self, archives: ArchiveController) -> None:
		"""Initialize the archive members.

		Parameters
		----------
		archives : ArchiveController
			Archives used by this operation.
		"""
		self.archives=archives;self.app=archives.app

	def refresh(self, project: ArchiveProject, name: str='') -> None:
		"""Refresh cached navigation and reveal the changed archive item.

		Parameters
		----------
		project : ArchiveProject
			Modified project.
		name : str, optional
			Item to select after rebuilding the contents tree.
		"""
		for path in list(self.app.project.cache):
			if path.is_relative_to(project.root):self.app.project.cache.pop(path,None)
		panel=self.app.dock_host.ensure_panel('archive');panel.populate();panel.select_member(project,name)
		self.app.update_tab_titles()
		if self.app.active_tab.session.archive is project:self.app.refresh_index();self.app.queue_rendering()
		self.app.status.set(f'Project {project.path.name} has unsaved changes.')

	def add_file(self, project: ArchiveProject, folder: str) -> None:
		"""Choose an external file to add to the selected archive folder.

		Parameters
		----------
		project : ArchiveProject
			Destination project.
		folder : str
			Destination folder, or an empty string for the root.
		"""
		paths=files.askopenfilenames(parent=self.app,title='Add files to archive',filetypes=[('All files','*')])
		if paths:self.add_paths(project,folder,[Path(path) for path in paths])

	def add_paths(self, project: ArchiveProject, folder: str, paths: list[Path]) -> bool:
		"""Stage imported file contents without overwriting existing members.

		Parameters
		----------
		project : ArchiveProject
			Destination project.
		folder : str
			Existing destination directory.
		paths : list of pathlib.Path
			External files to copy.

		Returns
		-------
		bool
			Whether all imports succeeded.
		"""
		values={str(PurePosixPath(folder)/path.name):path for path in paths}
		try:
			if len(values)!=len(paths):raise ValueError('Selected files have duplicate names.')
			project.changes.add(values)
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot add files',str(error),parent=self.app);return False
		self.refresh(project,next(iter(values),folder));return True

	def new_file(self, project: ArchiveProject, folder: str) -> None:
		"""Create an empty member and open its normal editor tab.

		Parameters
		----------
		project : ArchiveProject
			Destination project.
		folder : str
			Existing destination directory.
		"""
		name=simpledialog.askstring('New archive file','File name:',initialvalue='untitled.typ',parent=self.app)
		if not name:return
		name=str(PurePosixPath(folder)/name)
		try:project.changes.add({name:b''})
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot create file',str(error),parent=self.app);return
		self.refresh(project,name);self.archives.open_member(project,name)

	def new_folder(self, project: ArchiveProject, folder: str) -> None:
		"""Create an empty archive directory under the selected folder.

		Parameters
		----------
		project : ArchiveProject
			Destination project.
		folder : str
			Existing destination directory.
		"""
		name=simpledialog.askstring('New archive folder','Folder name:',parent=self.app)
		if not name:return
		name=str(PurePosixPath(folder)/name)
		try:project.changes.mkdir(name)
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot create folder',str(error),parent=self.app);return
		self.refresh(project,name)

	def delete(self, project: ArchiveProject, name: str) -> bool:
		"""Confirm subtree deletion and discard its associated editor tabs.

		Parameters
		----------
		project : ArchiveProject
			Owning project.
		name : str
			Selected file or folder.

		Returns
		-------
		bool
			Whether the selected subtree was deleted.
		"""
		try:project.changes.check_remove(name);affected=project.changes.affected(name)
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot delete archive item',str(error),parent=self.app);return False
		tabs=[tab for tab in self.app.tabs if tab.session.archive is project and tab.document.path.relative_to(project.root).as_posix() in affected]
		if any(tab.external_review_pending or tab.external_review_window is not None for tab in tabs):
			messagebox.showinfo('Disk review open','Finish the disk review before deleting these files.',parent=self.app);return False
		message=f'Delete {name} from {project.path.name}?'
		if name in project.folders:message+=f'\nThis removes the folder and all {len(affected)} files inside it.'
		if tabs:message+=f'\nIts {len(tabs)} open file tab(s), including unsaved edits and inline drafts, will be discarded.'
		message+='\nThe archive on disk changes when you save the project.'
		if not messagebox.askyesno('Delete archive item',message,parent=self.app):return False
		try:project.changes.remove(name)
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot delete archive item',str(error),parent=self.app);return False
		for tab in tabs:self.app.workspace_controller.discard_tab(tab)
		parent=str(PurePosixPath(name).parent);self.refresh(project,'' if parent=='.' else parent)
		return True

	def rename(self, project: ArchiveProject, name: str) -> None:
		"""Rename the selected file or folder using the same move operation.

		Parameters
		----------
		project : ArchiveProject
			Owning project.
		name : str
			Selected archive item.
		"""
		value=simpledialog.askstring('Rename archive item','New name:',initialvalue=PurePosixPath(name).name,parent=self.app)
		if value:self.move(project,name,str(PurePosixPath(name).parent/value))

	def move(self, project: ArchiveProject, source: str, destination: str) -> bool:
		"""Relocate members while retaining editor identities and undo histories.

		Parameters
		----------
		project : ArchiveProject
			Owning project.
		source : str
			Existing file or directory.
		destination : str
			New member path.

		Returns
		-------
		bool
			Whether the move succeeded.
		"""
		tabs=[tab for tab in self.app.tabs if tab.session.archive is project]
		for tab in tabs:
			if tab.external_review_pending or tab.external_review_window is not None:
				messagebox.showinfo('Disk review open','Finish the disk review before moving archive files.',parent=self.app);return False
			if not tab.finish_draft():return False
		manifest=next((tab.document for tab in tabs if tab.document.path==project.root/'typst.toml'),None)
		data=None if manifest is None else (('\ufeff' if manifest.bom else '')+manifest.text.replace('\n',manifest.newline)).encode('utf-8')
		try:
			affected=project.changes.affected(source)
			for tab in tabs:
				name=tab.document.path.relative_to(project.root).as_posix()
				if name in affected and PurePosixPath(name).suffix.lower()!=PurePosixPath(destination+name[len(source):]).suffix.lower():raise ValueError('Close this file tab before changing its extension.')
			mapping=project.changes.move(source,destination,data)
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot move archive item',str(error),parent=self.app);return False
		if not mapping and source==destination:return True
		changed=[]
		for tab in tabs:
			old=tab.document.path;name=old.relative_to(project.root).as_posix()
			if name in mapping:
				changed.append(tab);tab.document.path=project.root/mapping[name]
				if tab.session.backend is not None:tab.session.backend.path=tab.document.path;tab.session.backend.reload()
				self.app.set_external_change(tab,None)
			tab.project_entry=project.root/project.entry
		if manifest is not None:
			updated=(project.root/'typst.toml').read_bytes()
			if updated!=manifest.original_bytes:
				text=updated.decode('utf-8-sig').replace('\r\n','\n')
				if manifest.text!=text:
					manifest.replace(0,len(manifest.text),text)
					changed.extend(tab for tab in tabs if tab.document is manifest and tab not in changed)
				manifest.original_bytes=updated
		for tab in changed:
			if not tab.document.read_only:self.app.document_changed(tab,tab.editor.source_offset('insert'),preserve_cursor_positions=True)
		self.refresh(project,destination)
		self.app.status.set('Archive item moved. Save to commit; paths in source text are unchanged.')
		return True
