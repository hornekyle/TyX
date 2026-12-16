"""Coordinate document I/O, recent files and external-file review."""
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
	from tyx.services.file_observer import DiskSnapshot
	import pathlib
	import tyx.ui.components.body_preview
	import tyx.ui.panels.docking
	import tyx.ui.controllers.external_files
	import tyx.ui.components.folded
	import tyx.ui.dialogs.help
	import tyx.ui.menus
	import tyx.ui.dialogs.preferences
	import tyx.core.project
	import tyx.services.rendering
	import tyx.application.startup
	import tyx.core.syntax


from pathlib import Path
from tyx.ui.dialogs.prompts import messagebox


from tyx.core.document import DiskBaseline, Document, ExternalFileChangedError
from tyx.ui.workspace.view import DocumentTab
from tyx.application.file_types import file_type, open_file_filters, ViewerBackend


if TYPE_CHECKING:
	from tyx.ui.app import Application

class FileController:
	"""Coordinate document I/O, disk review and recent-file actions."""

	def __init__(self, app: Application) -> None:
		"""Initialize the file controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app = app
		self.observer = None
		self.watch_timer: str | None=None
		from tyx.ui.controllers.archives import ArchiveController
		self.archives=ArchiveController(app)
		self.type_openers: dict[str,Callable[[Path],DocumentTab | None]] = {'typz':self.archives.open,'lyx':self.import_lyx_path,'pdf':self.open_pdf,'image':self.open_image,'markdown':self.open_markdown}

	def ensure_observer(self) -> tyx.ui.controllers.external_files.ExternalFiles:
		"""Create the observer when first needed by a source or review action."""
		if self.watch_timer is not None:self.app.after_cancel(self.watch_timer);self.watch_timer=None
		if self.observer is None:
			from tyx.ui.controllers.external_files import ExternalFiles
			self.observer=ExternalFiles(self.app)
		return self.observer

	def start_watching(self) -> None:
		"""Start monitoring only for actual saved files or include paths."""
		self.sync_watches()

	def sync_watches(self) -> None:
		"""Reconcile monitoring on document and index lifecycle events."""
		if getattr(self.app,'_starting',False) or getattr(self.app,'_closing',False):return
		if self.observer is not None:self.observer.sync()
		elif self.watch_timer is None and self.has_watchable_files():
			self.watch_timer=self.app.after_idle(self.activate_observer)

	def has_watchable_files(self) -> bool:
		"""Report whether a document or project requires file monitoring."""
		return bool(self.app.project.watch_paths) or any(tab.document.path and (tab.document.original_bytes is not None or tab.session.file_type=='pdf') for tab in self.app.tabs)

	def activate_observer(self) -> None:
		"""Start native monitoring once the document's initial layout is queued."""
		self.watch_timer=None
		if not getattr(self.app,'_closing',False) and self.has_watchable_files():self.ensure_observer()

	def close(self) -> None:
		"""Close the file controller and release its resources."""
		if self.watch_timer is not None:self.app.after_cancel(self.watch_timer);self.watch_timer=None
		if self.observer is not None:self.observer.close()

	def refresh_recent_menu(self) -> None:
		"""Update just the recent submenu, preserving the main/global menu model."""
		menu = self.app.recent_menu
		with menu.batch_update():
			if menu.index('end') is not None: menu.delete(0, 'end')
			for number, value in enumerate(self.app.preferences.recent_files, 1):
				path = Path(value)
				menu.add_command(label=f'{number}. {path.name} — {path.parent}', underline=0, command=lambda p=value: self.app.open_path(p))
			if self.app.preferences.recent_files:
				menu.add_separator()
				menu.add_command(label='Clear Recent Files', command=self.app.clear_recent_files)
			else: menu.add_command(label='No recent files', state='disabled')
		self.app.file_menu.entryconfigure('Open Recent', state='normal' if self.app.preferences.recent_file_limit else 'disabled')

	def store_recent_files(self, files: list[str]) -> None:
		"""Store the recent files.

		Parameters
		----------
		files : list[str]
			Files used by this operation.
		"""
		try: self.app.preferences.update(workspace=replace(self.app.preferences.snapshot().workspace, recent_files=files))
		except OSError as error:
			# A settings failure must not turn a successful open/save into a failure.
			self.app.preferences.recent_files = files
			self.app.status.set(f'Cannot save recent file history: {error}')
		self.app.refresh_recent_menu()

	def remember_file(self, path: str | Path | None) -> None:
		"""Remember the file.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.
		"""
		if self.app.builds.is_generated(Path(path) if path is not None else None):return
		project=self.archives.project_for(Path(path)) if path is not None else None
		if project is not None:path=project.path
		limit = self.app.preferences.recent_file_limit
		if not limit: return
		from tyx.settings.preferences import normalize_recent_files
		files = normalize_recent_files([str(path), *self.app.preferences.recent_files], limit)
		if files != self.app.preferences.recent_files: self.app.store_recent_files(files)

	def clear_recent_files(self) -> None:
		"""Clear the recent files."""
		self.app.store_recent_files([])

	def confirm_discard(self) -> bool:
		"""Return the confirm discard for the file controller.

		Returns
		-------
		bool
			The confirm discard for the file controller.
		"""
		return self.app.confirm_document(self.app.active_tab)

	def confirm_document(self,owner: DocumentTab) -> bool:
		"""Return the confirm document for the file controller.

		Parameters
		----------
		owner : DocumentTab
			Object whose resource use is registered or being updated.

		Returns
		-------
		bool
			The confirm document for the file controller.
		"""
		if not owner.finish_draft():return False
		if not owner.document.dirty:return True
		name=owner.session.suggested_name
		answer=messagebox.askyesnocancel('Unsaved changes',f'Save {name} before continuing?',parent=self.app)
		return self.app.save_document(owner) if answer else answer is False

	def open(self) -> str:
		"""Open the file controller.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		from tyx.ui.dialogs import files as filedialog
		path = filedialog.askopenfilename(parent=self.app,title='Open document',initialdir=self.app.root_path,filetypes=open_file_filters())
		if path: self.app.open_path(path)
		return 'break'

	def import_lyx(self) -> str:
		"""Choose a native LyX file and open an unsaved Typst conversion.

		Returns
		-------
		str
			Imported document tab, or None if import is cancelled or fails.
		"""
		from tyx.ui.dialogs import files as filedialog
		path=filedialog.askopenfilename(parent=self.app,title='Import LyX document',initialdir=self.app.root_path,filetypes=[('LyX documents','*.lyx'),('All files','*')])
		if path:self.import_lyx_path(Path(path))
		return 'break'

	def import_lyx_path(self, path: Path) -> DocumentTab | None:
		"""Import basic structure while keeping the original file untouched.

		Parameters
		----------
		path : pathlib.Path
			LyX source to read and convert into a new document session.

		Returns
		-------
		DocumentTab or None
			Imported tab, or no tab if reading or conversion fails.
		"""
		from tyx.services.lyx import import_lyx_file
		try:
			path=path.resolve();result=import_lyx_file(path)
		except (OSError,ValueError,RuntimeError) as error:
			if self.app._startup_splash is not None:self.app._startup_splash.close()
			messagebox.showerror('Cannot import LyX document',str(error),parent=self.app);return None
		document=Document(result.text,inline_commands=self.app.inline_commands);document.saved=''
		self.attach_document(document,'typst',import_source=path)
		self.app.remember_file(path)
		warnings=sum(item.severity=='warning' for item in result.diagnostics)
		self.app.status.set(f'Imported {path.name} as unsaved Typst. Unsupported content is commented; {warnings} warning(s).')
		if hasattr(self.app,'global_menu'):self.app.global_menu.request_recovery()
		return self.app.active_tab

	def open_path(self,path: str | Path | None,project_entry: pathlib.Path|None=None,document: Document | None=None) -> DocumentTab | None:
		"""Open the path.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.
		project_entry : pathlib.Path | None, optional
			Project entry used by this operation.
		document : Document | None, optional
			Source document or shared document model.

		Returns
		-------
		DocumentTab | None
			Result of the operation, or None when no value is available.
		"""
		try:path = Path(path).resolve()
		except (OSError,ValueError,RuntimeError) as error:
			if self.app._startup_splash is not None:self.app._startup_splash.close()
			messagebox.showerror('Cannot open document',str(error),parent=self.app);return None
		project=self.archives.project_for(path)
		if project is not None:
			project_entry=project.root/project.entry
			member_type=file_type(path)
			if member_type is None or member_type.key not in ('typst','markdown','pdf','image'):
				return self.open_archive_text(path,project_entry)
		kind=file_type(path)
		if kind is not None and kind.action=='import':return self.type_openers[kind.key](path)
		for tab in self.app.tabs:
			if tab.document.path==path:
				if project_entry: tab.project_entry = project_entry
				self.app.activate_tab(tab)
				self.app.remember_file(path)
				if hasattr(self.app,'global_menu'):self.app.global_menu.request_recovery()
				return tab
		if kind is not None and kind.key in self.type_openers:return self.type_openers[kind.key](path)
		try: document = document or Document.load(path,self.app.inline_commands)
		except (OSError,ValueError,RuntimeError) as error:
			if self.app._startup_splash is not None:self.app._startup_splash.close()
			messagebox.showerror('Cannot open document',str(error),parent=self.app); return None
		# Keep any recent-history write failure reported during attachment visible.
		self.app.status.set(f'Opened {self.archives.describe(path)}')
		tab=self.attach_document(document,'typst',project_entry=project_entry or path)
		if hasattr(self.app,'global_menu'):self.app.global_menu.request_recovery()
		return tab

	def open_image(self, path: Path) -> DocumentTab | None:
		"""Open image bytes through the shared read-only viewer lifecycle.

		Parameters
		----------
		path : pathlib.Path
			Raster or SVG image to display.

		Returns
		-------
		DocumentTab or None
			Image tab, or no tab when SVG support is unavailable.
		"""
		from importlib.util import find_spec
		if path.suffix.lower()=='.svg' and any(find_spec(name) is None for name in ('typst','pymupdf')):
			messagebox.showerror('Cannot open SVG','Install the Python typst package and PyMuPDF in the environment running TyX.',parent=self.app);return None
		from tyx.services.images import ImageService
		document=Document(path=path);document.read_only=True
		tab=self.attach_document(document,'image',ImageService(path))
		self.app.status.set(f'Opened {self.archives.describe(path)}')
		return tab

	def open_pdf(self, path: Path) -> DocumentTab | None:
		"""Open the PDF.

		Parameters
		----------
		path : Path
			Filesystem path of the file or directory being processed.

		Returns
		-------
		DocumentTab | None
			Result of the operation, or None when no value is available.
		"""
		from importlib.util import find_spec
		if find_spec('pymupdf') is None:
			messagebox.showerror('Cannot open PDF','Install PyMuPDF in the Python environment running TyX.',parent=self.app);return None
		from tyx.services.pdf import PdfService
		document=Document(path=path);document.read_only=True
		tab=self.attach_document(document,'pdf',PdfService(path))
		self.app.status.set(f'Opened PDF: {path.name}')
		return tab

	def attach_document(self, document: Document, kind: str, backend: ViewerBackend | None=None, *, project_entry: Path | None=None, import_source: Path | None=None) -> DocumentTab:
		"""Attach the document.

		Parameters
		----------
		document : Document
			Source document or shared document model.
		kind : str
			Category identifying the source construct or requested operation.
		backend : ViewerBackend | None, optional
			Backend used by this operation.
		project_entry : Path | None, optional
			Project entry used by this operation.
		import_source : Path | None, optional
			Import source used by this operation.

		Returns
		-------
		DocumentTab
			Value produced by the requested operation.
		"""
		from tyx.application.documents import DocumentSession
		from tyx.ui.workspace.factory import create_view
		active=self.app.active_tab
		archive=self.archives.project_for(document.path)
		if archive is not None:project_entry=archive.root/archive.entry
		blank=active.session.file_type=='typst' and active.document.path is None and not active.document.text and not active.document.dirty and len(active.views)==1 and active.draft is None
		if kind=='typst' and blank:
			active.session.archive=archive
			active.document=document;active.project_entry=project_entry or document.path;active.session.import_source=import_source
			self.app.begin_reference_loading();self.app.document_changed(active)
			self.app.git_status.context_changed()
			history=self.app.dock_host.panels.get('git_history')
			if history is not None:history.context_changed()
			active.focus_editor()
			if document.path is not None:self.app.remember_file(document.path)
			return active
		placeholder=active if len(self.app.tabs)==1 and blank else None
		session=DocumentSession[DocumentTab](document,self.app.next_document_identity,self.app.preferences.default_zoom,project_entry=project_entry or document.path,import_source=import_source,file_type=kind,backend=backend,archive=archive)
		self.app.next_document_identity+=1
		tab=create_view(self.app,session)
		self.app.workspace_controller.model.add(session);tab.attach(self.app.notebook,project=False)
		self.app.activate_tab(tab,refresh_navigation=False)
		if not document.read_only:self.app.begin_reference_loading()
		self.app.document_changed(tab);tab.focus_editor()
		if document.path is not None:self.app.remember_file(document.path)
		if placeholder is not None:
			self.app.workspace_controller.model.remove(placeholder.session);self.app.notebook.forget(placeholder.frame);placeholder.destroy();self.app.update_tab_titles()
		return tab

	def open_archive_text(self, path: Path, project_entry: Path) -> DocumentTab | None:
		"""Open textual archive assets without interpreting their source.

		Parameters
		----------
		path : pathlib.Path
			Member to inspect or edit.
		project_entry : pathlib.Path
			Archive Typst entrypoint.

		Returns
		-------
		DocumentTab or None
			Plain source tab, or no tab for binary content.
		"""
		for tab in self.app.tabs:
			if tab.document.path==path:self.app.activate_tab(tab);return tab
		from tyx.core.plain import PlainDocument
		try:
			if path.stat().st_size>16*1024*1024:raise ValueError('This asset is too large for a text tab.')
			data=path.read_bytes()
			if b'\x00' in data:raise ValueError('This binary asset has no TyX viewer.')
			document=PlainDocument.from_bytes(data,path)
		except (OSError,ValueError) as error:
			messagebox.showinfo('Archive asset',f'{path.name}: {error}',parent=self.app);return None
		tab=self.attach_document(document,'text',project_entry=project_entry)
		self.app.status.set(f'Opened {self.archives.describe(path)}')
		return tab

	def open_markdown(self, path: Path) -> DocumentTab | None:
		"""Open the markdown.

		Parameters
		----------
		path : Path
			Filesystem path of the file or directory being processed.

		Returns
		-------
		DocumentTab | None
			Result of the operation, or None when no value is available.
		"""
		from tyx.core.markdown.document import MarkdownDocument
		try:document=MarkdownDocument.load(path,self.app.inline_commands)
		except (OSError,ValueError) as error:
			if self.app._startup_splash is not None:self.app._startup_splash.close()
			messagebox.showerror('Cannot open Markdown',str(error),parent=self.app);return None
		tab=self.attach_document(document,'markdown');self.app.status.set(f'Opened {self.archives.describe(path)}')
		return tab

	def set_external_change(self,tab: DocumentTab,snapshot: tyx.ui.controllers.external_files.DiskSnapshot|None) -> None:
		"""Set the external change.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot | None
			Captured immutable state to read, compare or restore.
		"""
		tab.external_change=snapshot
		for view in tab.views:
			if snapshot is None:
				if view.external_banner is not None:view.external_banner.pack_forget()
			else:
				banner=view.ensure_external_banner()
				text=('The file was removed or moved. Your editor contents are retained.' if snapshot.missing else
					f'Cannot read the disk version: {snapshot.error}' if snapshot.error else
					'This file changed on disk. Your editor contents and inline drafts have been retained.')
				view.external_label.configure(text=text)
				for button in (view.external_review,view.external_reload):button.state(['disabled'] if snapshot.error or snapshot.missing else ['!disabled'])
				if snapshot.missing:view.external_recreate.pack(side='left',padx=2)
				else:view.external_recreate.pack_forget()
				banner.pack(side='top',fill='x',before=view.gutter)
		self.app.update_tab_titles()

	def external_file_changed(self,snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
		"""Handle changes to the external file.

		Parameters
		----------
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot
			Captured immutable state to read, compare or restore.
		"""
		tab=next((tab for tab in self.app.tabs if tab.document.path==snapshot.path),None)
		if tab is not None:
			if snapshot.data is not None and snapshot.data==tab.document.original_bytes:
				if tab.external_change is not None:self.app.set_external_change(tab,None)
			else:self.app.set_external_change(tab,snapshot)
		else:
			# Unopened includes have no local edits. Refresh their cached source and index.
			current=next((doc for doc in self.app.project_documents if doc.path==snapshot.path),None)
			if snapshot.data is not None and current is not None and current.original_bytes==snapshot.data:return
			if snapshot.data is not None:
				doc=Document.from_bytes(snapshot.data,snapshot.path,self.app.inline_commands)
				self.app.project.cache[doc.path]=(snapshot.signature[:2],doc)
			else:self.app.project.cache.pop(snapshot.path,None)
			self.app.refresh_index()

	def can_review_disk(self,tab: DocumentTab) -> bool:
		"""Report whether the current state allows review disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.

		Returns
		-------
		bool
			Whether the current state allows review disk.
		"""
		window=tab.external_review_window
		if window is not None and window.winfo_exists():
			window.lift();self.app.status.set('Finish the open disk review first.');return False
		if tab.document.path is None:
			self.app.status.set('Save this document before reviewing its disk version.');return False
		if any(view.draft is not None for view in tab.views):
			messagebox.showinfo('Inline edit in progress','Apply or cancel the inline edit before reloading or merging. Your draft has been retained.',parent=self.app);return False
		return True

	def apply_disk_version(self,tab: DocumentTab,snapshot: tyx.ui.controllers.external_files.DiskSnapshot,text: str | None=None) -> None:
		"""Apply the disk version.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot
			Captured immutable state to read, compare or restore.
		text : str | None, optional
			Text to inspect, display or transform.
		"""
		target=self.app.active_view if tab is self.app.active_tab else tab
		cursor=target.editor.source_offset('insert');view=target.editor.yview()
		tab.document.use_disk_version(snapshot.data,text)
		self.app.set_external_change(tab,None)
		self.app.document_changed(target,min(cursor,len(tab.document.text)),preserve_cursor_positions=True)
		if view:target.editor.yview_moveto(view[0])
		if tab is self.app.active_tab:target.editor.focus_set()
		self.app.status.set('Reloaded disk version (Undo restores prior editor text).' if text is None else 'Merged text applied to editor. Save to write it to disk.')

	def review_disk(self,tab: DocumentTab) -> None:
		"""Review the disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		if tab.session.backend is not None:tab.session.backend.reload();return
		if tab.external_review_window is not None and tab.external_review_window.winfo_exists():
			tab.external_review_window.lift();return
		if tab.external_review_pending or not self.app.can_review_disk(tab):return
		tab.external_review_pending=True
		self.app.activate_tab(tab)
		def ready(snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
			"""Open external-change review after the disk snapshot is ready.

			Parameters
			----------
			snapshot : tyx.ui.controllers.external_files.DiskSnapshot
				Captured immutable state to read, compare or restore.
			"""
			tab.external_review_pending=False
			if snapshot.error or snapshot.missing:
				self.app.set_external_change(tab,snapshot);self.app.status.set(snapshot.error or 'The disk file is missing. Use Save As or Recreate File.');return
			if not self.app.can_review_disk(tab):return
			from tyx.ui.dialogs.external import ExternalReview
			window=tab.external_review_window=ExternalReview(self.app,tab,snapshot)
			try:window.show()
			finally:tab.external_review_window=None
		self.app.external_files.read(tab,ready)

	def reload_disk(self,tab: DocumentTab) -> None:
		"""Reload the disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		if tab.session.backend is not None:tab.session.backend.reload();return
		if not self.app.can_review_disk(tab):return
		def ready(snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
			"""Apply a completed disk reload to its still-active document.

			Parameters
			----------
			snapshot : tyx.ui.controllers.external_files.DiskSnapshot
				Captured immutable state to read, compare or restore.
			"""
			if not self.app.can_review_disk(tab):return
			if snapshot.error or snapshot.missing:
				self.app.set_external_change(tab,snapshot);return
			if not tab.document.dirty:
				self.app.apply_disk_version(tab,snapshot);return
			revision=tab.document.revision
			if not messagebox.askyesno('Reload from disk','Replace your unsaved editor text with the disk version? Undo can restore your text.',parent=self.app):return
			def verified(latest: DiskSnapshot) -> None:
				"""Apply the reload after checking that its disk revision is current.

				Parameters
				----------
				latest : DiskSnapshot
					Latest used by this operation.
				"""
				if not self.app.can_review_disk(tab):return
				if latest.error or latest.missing or latest.data!=snapshot.data or tab.document.revision!=revision:
					self.app.set_external_change(tab,latest);self.app.status.set('The file or editor changed again. Review before reloading.');return
				self.app.apply_disk_version(tab,latest)
			self.app.external_files.read(tab,verified)
		self.app.external_files.read(tab,ready)

	def recreate_disk(self,tab: DocumentTab) -> None:
		"""Recreate the disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		if not self.app.can_review_disk(tab):return
		def ready(snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
			"""Recreate the missing file after the asynchronous disk check.

			Parameters
			----------
			snapshot : tyx.ui.controllers.external_files.DiskSnapshot
				Captured immutable state to read, compare or restore.
			"""
			if not self.app.can_review_disk(tab):return
			if not snapshot.missing:
				self.app.external_file_changed(snapshot);self.app.status.set('The file is available again. Review its disk version before saving.');return
			if not messagebox.askyesno('Recreate file',f'Recreate {tab.document.path} from the editor contents?',parent=self.app):return
			try:tab.document.save(baseline=DiskBaseline(None))
			except OSError as error:messagebox.showerror('Cannot recreate file',str(error),parent=self.app);return
			self.app.set_external_change(tab,None);self.app.update_tab_titles();self.app.status.set('Recreated file from editor contents.')
		self.app.external_files.read(tab,ready)

	def load_path(self,path: str | Path | None) -> DocumentTab | None:
		"""Load the path.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.

		Returns
		-------
		DocumentTab | None
			Result of the operation, or None when no value is available.
		"""
		return self.app.open_path(path)

	def save_all(self) -> bool:
		"""Save the all.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		for owner in list(self.app.tabs):
			if not owner.finish_draft(confirm=False):return False
			if owner.document.dirty or owner is self.app.active_tab and owner.document.path is None and (owner.document.text or not self.archives.projects):
				if not self.app.save_document(owner):return False
		for project in list(self.archives.projects.values()):
			if project.dirty and not self.archives.save(project):return False
		self.app.refresh_index();self.app.update_reference_access()
		return True

	def save_document(self,owner: DocumentTab) -> bool:
		"""Save the document.

		Parameters
		----------
		owner : DocumentTab
			Object whose resource use is registered or being updated.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		if owner.document.read_only:return True
		if not owner.finish_draft(confirm=False):return False
		if owner.session.archive is not None:return self.archives.save(owner.session.archive)
		path=owner.document.path
		if path is None:
			from tyx.ui.dialogs import files as filedialog
			name=owner.session.suggested_name
			path=filedialog.asksaveasfilename(parent=self.app,title=f'Save document {owner.identity_number+1}',initialdir=owner.root_path,defaultextension=owner.session.default_suffix,initialfile=name,filetypes=[('Document','*'+owner.session.default_suffix)])
		return self.app.save_tab_to(owner,path) if path else False

	def save(self) -> bool:
		"""Save the file controller.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.app.save_document(self.app.active_tab)

	def save_as(self) -> bool:
		"""Save the as.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		if self.app.document.read_only:return False
		if self.app.active_tab.session.archive is not None:return self.archives.save_as(self.app.active_tab.session.archive)
		if not self.app.finish_draft(confirm=False):
			return False
		from tyx.ui.dialogs import files as filedialog
		origin=self.app.document.path or self.app.active_tab.session.import_source
		name=self.app.active_tab.session.suggested_name
		path = filedialog.asksaveasfilename(parent=self.app, title=f'Save {self.app.active_tab.session.file_type.title()} document', initialdir=origin.parent if origin else None, defaultextension=self.app.active_tab.session.default_suffix, initialfile=name, filetypes=[("Document", "*"+self.app.active_tab.session.default_suffix)])
		return self.app.save_to(path) if path else False

	def save_to(self,path: str | Path | None) -> bool:
		"""Save the to.

		Parameters
		----------
		path : str | Path | None
			Destination path for the generated or saved file.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.app.save_tab_to(self.app.active_tab,path)

	def save_tab_to(self,owner: DocumentTab,path: str | Path | None) -> bool:
		"""Save the tab to.

		Parameters
		----------
		owner : DocumentTab
			Object whose resource use is registered or being updated.
		path : str | Path | None
			Destination path for the generated or saved file.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		if owner.document.read_only:return False
		if not owner.finish_draft(confirm=False):return False
		if owner.session.archive is not None:return self.archives.save(owner.session.archive,Path(path) if path and Path(path).suffix.lower()=='.typz' else None)
		try:
			destination=Path(path).resolve();document=owner.document
			if destination==owner.session.import_source:
				raise OSError('Choose a .typ destination; the original LyX file is retained.')
			if any(tab is not owner and tab.document.path==destination for tab in self.app.tabs):
				raise OSError('This file is already open in another tab.')
			old_path=document.path;document.save(path)
			if owner.project_entry in (None,old_path):owner.project_entry=document.path
			if old_path is not None:
				for tab in self.app.tabs:
					if tab.project_entry==old_path:tab.project_entry=document.path
			view=self.app.active_view if owner is self.app.active_tab else owner
			self.app.document_changed(view,view.editor.source_offset('insert'))
			self.app.set_external_change(owner,None)
			self.app.status.set(f'Saved {document.path}');self.app.remember_file(document.path)
			if old_path!=document.path and owner is self.app.active_tab:
				self.app.git_status.context_changed()
				history=self.app.dock_host.panels.get('git_history')
				if history is not None:history.context_changed()
			self.sync_watches()
			return True
		except ExternalFileChangedError:
			if owner is self.app.active_tab:self.app.review_disk(owner)
			else:
				self.app.external_files.read(owner,lambda snapshot:self.app.set_external_change(owner,snapshot))
				self.app.status.set(f'Cannot save {owner.document.path.name}: changed on disk. Select its tab to review changes.')
			return False
		except (OSError,ValueError,RuntimeError) as error:
			messagebox.showerror('Cannot save document',str(error),parent=self.app);return False
