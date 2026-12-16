"""Native external file drops routed to editor panes or archive imports."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
from collections.abc import Callable
import tkinter as tk
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.services.typz import ArchiveProject
	from tyx.ui.workspace.view import DocumentView


class FileDropController:
	"""Enable tkinterdnd2 once and retain only application-lifetime bindings.

	Parameters
	----------
	app : Application
		Document workspace and archive owner.
	"""
	def __init__(self, app: Application) -> None:
		"""Initialize the file drop controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app=app;self.pending: set[str]=set();self.available=False;self.error=''
		try:
			from tkinterdnd2 import TkinterDnD
			TkinterDnD.require(app)
			self.register(app.workspace,self.open_drop)
			self.available=True
			panel=app.dock_host.panels.get('archive')
			if panel is not None:self.register_archive(panel)
		except (ImportError,AttributeError,RuntimeError,tk.TclError,OSError) as error:
			self.error=str(error);app.status.set('External file drops unavailable: '+self.error)

	def register_archive(self, panel: Any) -> None:
		"""Register native archive targets only once the archive panel exists."""
		if not self.available:return
		try:
			self.register(panel.content,self.archive_drop);self.register(panel.tree,self.archive_drop)
			self.archive_window=str(panel.tree.winfo_toplevel())
			panel.bind('<Map>',self.refresh_archive_targets,add=True)
		except (ImportError,AttributeError,RuntimeError,tk.TclError,OSError) as error:
			self.error=str(error);self.app.status.set('Archive file drops unavailable: '+self.error)

	def register(self, widget: tk.Misc, callback: Callable[[Any],str]) -> None:
		"""Register a file-only native target without registering drag sources.

		Parameters
		----------
		widget : tkinter.Misc
			Workspace or archive widget.
		callback : callable
			Drop receiver returning a native action.
		"""
		from tkinterdnd2 import TkinterDnD
		TkinterDnD.DnDWrapper.drop_target_register(widget,'DND_Files')
		# Hover callbacks must omit %D: requesting it fetches the source payload.
		action=widget.register(lambda:'copy' if widget is self.app.workspace or self.app.files.archives.projects else 'refuse_drop')
		for sequence in ('<<DropEnter>>','<<DropPosition>>'):widget.tk.call('bind',str(widget),sequence,action)
		TkinterDnD.DnDWrapper.dnd_bind(widget,'<<Drop>>',callback)

	def refresh_archive_targets(self, event: tk.Event) -> None:
		"""Register the native window again when the archive dock is floated.

		Parameters
		----------
		event : tkinter.Event
			Panel map notification after its native toplevel changes.
		"""
		panel=self.app.dock_host.panels.get('archive')
		if not self.available or panel is None or event.widget is not panel:return
		window=str(panel.tree.winfo_toplevel())
		if window==self.archive_window:return
		from tkinterdnd2 import TkinterDnD
		for widget in (panel.content,panel.tree):TkinterDnD.DnDWrapper.drop_target_register(widget,'DND_Files')
		self.archive_window=window

	def paths(self, data: str) -> list[Path]:
		"""Decode the native Tcl file list without splitting spaces or braces.

		Parameters
		----------
		data : str
			Native DND_Files payload.

		Returns
		-------
		list of pathlib.Path
			Distinct existing regular files, or an empty list on rejection.
		"""
		try:
			paths=list(dict.fromkeys(Path(value).resolve() for value in self.app.tk.splitlist(data)))
			if not paths or any(not path.is_file() for path in paths):raise ValueError('Drop existing files; folders cannot be imported this way.')
			return paths
		except (tk.TclError,OSError,ValueError,RuntimeError) as error:
			self.app.status.set('Cannot drop files: '+str(error));return []

	def defer(self, callback: Callable[[],None]) -> None:
		"""Finish native negotiation before opening files or import error dialogs.

		Parameters
		----------
		callback : callable
			Application action executed once after the drop callback returns.
		"""
		def execute() -> None:
			"""Execute the queued file-drop action after returning to the UI loop."""
			self.pending.discard(timer)
			if not getattr(self.app,'_closing',False):callback()
		timer=self.app.after_idle(execute);self.pending.add(timer)

	def open_drop(self, event: Any) -> str:
		"""Open external files in the pane underneath the drop position.

		Parameters
		----------
		event : tkinterdnd2.DnDEvent
			Native file payload and root coordinates.

		Returns
		-------
		str
			Copy action, or rejection of an invalid file list.
		"""
		paths=self.paths(event.data)
		if not paths:return 'refuse_drop'
		widget=self.app.winfo_containing(event.x_root,event.y_root);view=None
		while widget is not None:
			view=getattr(widget,'workspace_view',None)
			if view is not None:break
			widget=widget.master
		self.defer(lambda:self.open_paths(paths,view));return 'copy'

	def open_paths(self, paths: list[Path], view: DocumentView | None) -> None:
		"""Use ordinary file routing and focus the captured destination pane.

		Parameters
		----------
		paths : list of pathlib.Path
			Dropped files in their native order.
		view : DocumentView or None
			Pane captured before leaving the native drop callback.
		"""
		if view is not None and any(leaf.view is view for leaf in self.app.workspace.leaves()):self.app.workspace.focus(view)
		for path in paths:self.app.open_path(path)

	def destination(self, event: Any) -> tuple[ArchiveProject | None,str]:
		"""Resolve the pointed folder, file parent or selected archive folder.

		Parameters
		----------
		event : tkinterdnd2.DnDEvent
			Native root coordinates over the archive contents panel.

		Returns
		-------
		tuple of ArchiveProject or None and str
			Destination project and member folder.
		"""
		panel=self.app.dock_host.panels['archive'];row=panel.tree.identify_row(event.y_root-panel.tree.winfo_rooty())
		project,name=panel.entries.get(row,panel.selected())
		if project is not None and name in project.names:
			name=str(PurePosixPath(name).parent);name='' if name=='.' else name
		return project,name

	def archive_drop(self, event: Any) -> str:
		"""Copy external files into the pointed archive through staged imports.

		Parameters
		----------
		event : tkinterdnd2.DnDEvent
			Native file payload and root coordinates.

		Returns
		-------
		str
			Copy action, or rejection when no project or files are available.
		"""
		project,folder=self.destination(event)
		if project is None:self.app.status.set('Open or create an archive before dropping files into Archive contents.');return 'refuse_drop'
		paths=self.paths(event.data)
		if not paths:return 'refuse_drop'
		self.defer(lambda:self.import_paths(project,folder,paths));return 'copy'

	def import_paths(self, project: ArchiveProject, folder: str, paths: list[Path]) -> None:
		"""Skip closed projects and reuse atomic collision-checked file imports.

		Parameters
		----------
		project : ArchiveProject
			Captured destination archive.
		folder : str
			Captured destination folder.
		paths : list of pathlib.Path
			External files retained at their original locations.
		"""
		archives=self.app.files.archives
		if archives.projects.get(project.path) is not project:return
		archives.members.add_paths(project,folder,paths)

	def close(self) -> None:
		"""Cancel deferred drops before application widgets are destroyed."""
		for timer in self.pending:self.app.after_cancel(timer)
		self.pending.clear()
