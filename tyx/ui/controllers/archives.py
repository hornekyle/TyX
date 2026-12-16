"""Open archive projects off-thread and coordinate member tabs and saves."""
from __future__ import annotations
from concurrent.futures import Future
from pathlib import Path
from typing import Callable, TYPE_CHECKING
from tyx.ui.dialogs.prompts import messagebox
from tyx.ui.completion_dispatch import watch_completion

if TYPE_CHECKING:
	from concurrent.futures import ThreadPoolExecutor
	from tyx.ui.controllers.archive_members import ArchiveMembers
	from tyx.services.typz import ArchiveProject
	from tyx.ui.app import Application
	from tyx.ui.workspace.view import DocumentView


class ArchiveController:
	"""Own project extraction independently of individual file tabs.

	Parameters
	----------
	app : Application
		Application containing file and docking controllers.
	"""
	def __init__(self, app: Application) -> None:
		"""Initialize the archive controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app=app;self.projects: dict[Path,ArchiveProject]={}
		self._members: ArchiveMembers | None=None
		self.pool: ThreadPoolExecutor | None=None
		self.pending: dict[Path,Future[ArchiveProject]]={};self.closed=False

	@property
	def members(self) -> ArchiveMembers:
		"""Load archive member operations and dialogs on first use."""
		if self._members is None:
			from tyx.ui.controllers.archive_members import ArchiveMembers
			self._members=ArchiveMembers(self)
		return self._members

	def project_for(self, path: Path | None) -> ArchiveProject | None:
		"""Find the owner of an extracted member.

		Parameters
		----------
		path : pathlib.Path or None
			Member path or unsaved document.

		Returns
		-------
		ArchiveProject or None
			Owning archive project.
		"""
		return next((project for project in self.projects.values() if path is not None and project.contains(path)),None)

	def describe(self, path: Path) -> str:
		"""Describe a member using its public archive name and relative path.

		Parameters
		----------
		path : pathlib.Path
			Source document path.

		Returns
		-------
		str
			User-facing path without extraction details.
		"""
		project=self.project_for(path)
		return f'{path.relative_to(project.root).as_posix()} in {project.path.name}' if project is not None else str(path)

	def new_project(self) -> None:
		"""Choose a new archive filename and create its minimal project."""
		from tyx.ui.dialogs import files
		path=files.asksaveasfilename(parent=self.app,title='New Typst archive project',initialfile='Untitled.typz',defaultextension='.typz',filetypes=[('Typst project','*.typz')])
		if not path:return
		path=Path(path).resolve()
		if path in self.projects or path in self.pending or path.exists():
			messagebox.showerror('Cannot create project','Choose a new filename; that file is already present or open.',parent=self.app);return
		self.app.status.set(f'Creating project: {path.name}…')
		self.submit(path,create_project)

	def open_project(self) -> None:
		"""Choose an existing Typst archive to open as a project."""
		from tyx.ui.dialogs import files
		path=files.askopenfilename(parent=self.app,title='Open Typst archive project',filetypes=[('Typst project','*.typz')])
		if path:self.open(Path(path).resolve())

	def open(self, path: Path) -> None:
		"""Queue archive validation and extraction without blocking Tk.

		Parameters
		----------
		path : pathlib.Path
			Archive selected by the user.
		"""
		if path in self.projects:
			project=self.projects[path];self.open_member(project,project.entry);self.app.show_panel('archive');return
		self.app.status.set(f'Opening project: {path.name}…')
		if path not in self.pending:self.submit(path,load_project)

	def submit(self, path: Path, load: Callable[[Path],ArchiveProject]) -> None:
		"""Start a project job and subscribe to its single completion."""
		if self.closed:return
		if self.pool is None:
			from concurrent.futures import ThreadPoolExecutor
			self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='project-open')
		future=self.pool.submit(load,path)
		self.pending[path]=future
		watch_completion(self.app,future,lambda result:self.completed(path,result))

	def completed(self, path: Path, future: Future[ArchiveProject]) -> None:
		"""Deliver the completed project on the Tk event loop."""
		if self.closed or self.pending.get(path) is not future:return
		del self.pending[path]
		try:project=future.result()
		except Exception as error:
			messagebox.showerror('Cannot open Typst project',str(error),parent=self.app);return
		self.projects[path]=project
		self.app.dock_host.ensure_panel('archive').populate()
		self.open_member(project,project.entry);self.app.remember_file(path);self.app.show_panel('archive')
		self.app.git_status.context_changed()
		history=self.app.dock_host.panels.get('git_history')
		if history is not None:history.context_changed()

	def open_member(self, project: ArchiveProject, name: str) -> DocumentView | None:
		"""Open a supported member in a normal reusable document tab.

		Parameters
		----------
		project : ArchiveProject
			Extracted project owning the member.
		name : str
			Project-relative file name.

		Returns
		-------
		DocumentView or None
			Opened tab, or no tab for an unsupported asset.
		"""
		if name not in project.names:return None
		path=project.root/name
		tab=self.app.open_path(path,project_entry=project.root/project.entry)
		if tab is not None:self.app.dock_host.ensure_panel('archive').select_path(path)
		return tab

	def save(self, project: ArchiveProject, destination: Path | None=None) -> bool:
		"""Commit all open member buffers in one archive replacement.

		Parameters
		----------
		project : ArchiveProject
			Owning archive.
		destination : pathlib.Path, optional
			Save As archive destination.

		Returns
		-------
		bool
			Whether the entire save succeeded.
		"""
		tabs=[tab for tab in self.app.tabs if tab.session.archive is project and not tab.document.read_only]
		for tab in tabs:
			if not tab.finish_draft(confirm=False):return False
		documents=[tab.document for tab in tabs]
		values={doc.path:doc.original_bytes if not doc.dirty and doc.original_bytes is not None else (('\ufeff' if doc.bom else '')+doc.text.replace('\n',doc.newline)).encode('utf-8') for doc in documents}
		old=project.path
		try:
			if destination is not None and destination.resolve() in self.projects and self.projects[destination.resolve()] is not project:raise ValueError('That archive is already open.')
			project.save(values,destination)
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot save project',str(error),parent=self.app);return False
		for doc in documents:doc.saved=doc.text;doc.original_bytes=values[doc.path]
		self.projects.pop(old,None);self.projects[project.path]=project
		for tab in self.app.tabs:
			if tab.session.archive is project:tab.project_entry=project.root/project.entry
		self.app.dock_host.ensure_panel('archive').populate();self.app.update_tab_titles();self.app.remember_file(project.path)
		self.app.status.set(f'Saved project {project.path.name}')
		return True

	def save_as(self, project: ArchiveProject) -> bool:
		"""Choose another archive path while retaining the extracted project.

		Parameters
		----------
		project : ArchiveProject
			Current project.

		Returns
		-------
		bool
			Whether a copy was saved.
		"""
		from tyx.ui.dialogs import files
		path=files.asksaveasfilename(parent=self.app,title='Save project as',initialdir=project.path.parent,initialfile=project.path.name,defaultextension='.typz',filetypes=[('Typst project','*.typz')])
		return self.save(project,Path(path)) if path else False

	def close_project(self, project: ArchiveProject) -> None:
		"""Close member tabs through their normal unsaved-edit checks.

		Parameters
		----------
		project : ArchiveProject
			Project selected in the archive browser.
		"""
		if not self.confirm_project(project):return
		for tab in list(self.app.tabs):
			if tab.session.archive is project:self.app.workspace_controller.discard_tab(tab)
		self.projects.pop(project.path,None);project.close()
		self.app.dock_host.ensure_panel('archive').populate()

	def confirm_project(self, project: ArchiveProject) -> bool:
		"""Review all unsaved source and membership changes once per project.

		Parameters
		----------
		project : ArchiveProject
			Project about to be closed.

		Returns
		-------
		bool
			Whether closing may proceed.
		"""
		tabs=[tab for tab in self.app.tabs if tab.session.archive is project]
		for tab in tabs:
			if not tab.finish_draft():return False
		if not project.dirty and not any(tab.document.dirty for tab in tabs):return True
		answer=messagebox.askyesnocancel('Unsaved project changes',f'Save changes to {project.path.name} before closing? This includes added, deleted and moved archive items.',parent=self.app)
		return self.save(project) if answer else answer is False

	def close(self) -> None:
		"""Cancel delivery and clean extracted files after background opens finish."""
		self.closed=True
		for future in self.pending.values():
			if not future.cancel():future.add_done_callback(dispose_project)
		self.pending.clear()
		if self.pool is not None:self.pool.shutdown(wait=False,cancel_futures=True)
		for project in self.projects.values():project.close()
		self.projects.clear()


def dispose_project(future: Future[ArchiveProject]) -> None:
	"""Clean an abandoned background result without accessing Tk.

	Parameters
	----------
	future : concurrent.futures.Future
		Pending project open abandoned at application shutdown.
	"""
	try:future.result().close()
	except Exception:pass


def load_project(path: Path) -> ArchiveProject:
	"""Load optional archive libraries only when an archive is requested.

	Parameters
	----------
	path : pathlib.Path
		Archive selected by the user.

	Returns
	-------
	ArchiveProject
		Validated, extracted project.
	"""
	return archive_type()(path)


def create_project(path: Path) -> ArchiveProject:
	"""Create and open a minimal archive in the project worker.

	Parameters
	----------
	path : pathlib.Path
		New archive filename.

	Returns
	-------
	ArchiveProject
		New project with an empty main.typ file.
	"""
	return archive_type().create(path)


def archive_type() -> type[ArchiveProject]:
	"""Load archive dependencies only when creating or opening a project.

	Returns
	-------
	type of ArchiveProject
		Available archive implementation.
	"""
	try:
		from tyx.services.typz import ArchiveProject
	except ModuleNotFoundError as error:
		raise RuntimeError('Archive projects require tomlkit, and backports.zstd on Python before 3.14. Install them in the Python environment running TyX.') from error
	return ArchiveProject
