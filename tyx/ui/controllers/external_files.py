"""Deliver background disk observations through the Tk event loop."""
from __future__ import annotations
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.workspace.view import DocumentTab
	import pathlib
	import types
	import tyx.ui.app
	import tyx.core.document
	import tyx.ui.workspace.view


from concurrent.futures import ThreadPoolExecutor
from tyx.services.file_observer import DiskSnapshot, signature, read_snapshot, FileObserver
from tyx.core.merge import CONFLICT_LINES, MergePart, has_conflicts, merge_parts, merge_text
from pathlib import Path


class ExternalFiles:
	"""Observe files off-thread and deliver changes on the Tk event loop.

	Observe saved tabs/includes off the Tk thread; deliver changes on Tk's
	loop.

	Parameters
	----------
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	"""
	def __init__(self,app: tyx.ui.app.Application) -> None:
		"""Initialize the external files.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		self.app = app; self.observer = FileObserver(); self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix='file-changes')
		self.future = None; self.actions = {}; self.deliveries = set(); self.closed = False
		self.pending_paths: set[Path]=set()
		self.source_paths: set[Path]=set()
		self.watched: set[Path]=set()
		self.timer=None;self.subscription_timer=None
		from tyx.services.file_events import FileEvents
		self.events=FileEvents(app,self.changed)
		self.sync()
		self.focus_binding = app.bind('<FocusIn>',lambda event:self.check_now() if event.widget is app else None,add=True)

	def paths(self) -> set[pathlib.Path]:
		"""Return the paths for the external files.

		Returns
		-------
		set[pathlib.Path]
			The paths for the external files.
		"""
		paths={tab.document.path for tab in self.app.tabs if tab.document.path and tab.document.original_bytes is not None}
		return paths | self.app.project.watch_paths

	def check_now(self) -> None:
		"""Check all subscribed sources on window activation or explicit request."""
		if self.closed:return
		self.sync()
		self.pending_paths.update(self.source_paths)
		if self.pending_paths and self.future is None:self.wake()
		if self.events.observer is None and self.subscription_timer is None:
			for backend in self.pdfs().values():backend.reload()

	def pdfs(self) -> dict:
		"""Return the currently open PDF backends without importing PDF support."""
		return {tab.document.path:tab.session.backend for tab in self.app.tabs if tab.session.file_type=='pdf' and tab.document.path and tab.session.backend is not None}

	def sync(self) -> None:
		"""Compute subscriptions once per document or include-graph change."""
		if self.closed:return
		source_paths=self.paths()
		self.pending_paths.update(source_paths-self.source_paths)
		self.source_paths=source_paths
		paths=source_paths|set(self.pdfs())
		if paths!=self.watched:
			self.watched=paths
			if self.subscription_timer is None:self.subscription_timer=self.app.after_idle(self.apply_subscriptions)
		elif self.pending_paths and self.subscription_timer is None and self.future is None:self.wake()

	def apply_subscriptions(self) -> None:
		"""Register native watches after the initial editor has been installed."""
		self.subscription_timer=None
		if self.closed:return
		self.events.update(self.watched)
		if self.events.error:self.app.status.set("Native file monitoring unavailable: "+self.events.error)
		if self.pending_paths and self.future is None:self.wake()

	def changed(self,paths: set[Path]) -> None:
		"""Check only the source files reported by a native notification."""
		if self.closed:return
		for path,backend in self.pdfs().items():
			if self.events.normalize(path) in paths:backend.reload()
		self.pending_paths.update(path for path in self.source_paths if self.events.normalize(path) in paths)
		if self.pending_paths and self.future is None:self.wake()

	def known_signatures(self, paths: set[Path]) -> dict[Path, tuple[int, ...]]:
		"""Reuse signatures of bytes already loaded by the editor or project index."""
		documents={doc.path:doc for doc in self.app.project_documents if doc.path is not None}
		documents.update((tab.document.path,tab.document) for tab in self.app.tabs if tab.document.path is not None)
		return {path:stamp for path,doc in documents.items() if path in paths and (stamp:=doc.baseline_signature) is not None}

	def wake(self) -> None:
		if not self.closed and self.timer is None:self.timer=self.app.after_idle(self.poll)

	def read(self,tab: tyx.ui.workspace.view.DocumentTab,callback: Callable[[DiskSnapshot], None]|types.BuiltinFunctionType) -> None:
		"""Read the external files.

		Parameters
		----------
		tab : tyx.ui.workspace.view.DocumentTab
			Document tab affected by the operation.
		callback : Callable[[DiskSnapshot], None] | types.BuiltinFunctionType
			Callable invoked when the operation produces its result.
		"""
		if self.closed or tab not in self.app.tabs or not tab.document.path:return
		future=self.pool.submit(read_snapshot,tab.document.path)
		self.actions[future]=(tab,tab.document,callback)
		from tyx.ui.completion_dispatch import watch_completion
		watch_completion(self.app,future,lambda result:self.wake())

	def poll(self) -> None:
		"""Collect completed external files work and dispatch pending results."""
		self.timer=None
		if self.closed:return
		for future,(tab,doc,callback) in list(self.actions.items()):
			if not future.done():continue
			del self.actions[future]
			if tab in self.app.tabs and tab.document is doc:
				try:snapshot=future.result()
				except Exception as error:snapshot=DiskSnapshot(doc.path,error=str(error))
				timer=[None]
				def deliver(tab: tyx.ui.workspace.view.DocumentTab=tab,doc: tyx.core.document.Document=doc,callback: Callable[[DiskSnapshot], None]|types.BuiltinFunctionType=callback,snapshot: DiskSnapshot=snapshot,timer: list[str]=timer) -> None:
					"""Deliver an observed disk update to its still-active document session.

					Parameters
					----------
					tab : tyx.ui.workspace.view.DocumentTab, optional
						Document tab affected by the operation.
					doc : tyx.core.document.Document, optional
						Doc used by this operation.
					callback : Callable[[DiskSnapshot], None] | types.BuiltinFunctionType, optional
						Callable invoked when the operation produces its result.
					snapshot : DiskSnapshot, optional
						Captured immutable state to read, compare or restore.
					timer : list[str], optional
						Timer used by this operation.
					"""
					self.deliveries.discard(timer[0])
					if not self.closed and tab in self.app.tabs and tab.document is doc:
						callback(snapshot if doc.path==snapshot.path else DiskSnapshot(doc.path,error='The document path changed while reading. Try again.'))
				timer[0]=self.app.after_idle(deliver);self.deliveries.add(timer[0])
		if self.future is not None and self.future[0].done():
			future,baselines=self.future;self.future=None
			try:changes=future.result()
			except Exception as error:self.app.status.set(f'File monitoring failed: {error}');changes=[]
			tracked=self.source_paths
			for snapshot in changes:
				if snapshot.path not in tracked:continue
				tab=next((tab for tab in self.app.tabs if tab.document.path==snapshot.path),None)
				if tab is not None and baselines.get(snapshot.path) is not tab.document.original_bytes:
					self.observer.stamps.pop(snapshot.path,None);self.pending_paths.add(snapshot.path);continue
				self.app.external_file_changed(snapshot)
		if self.future is None and self.pending_paths and self.subscription_timer is None:
			paths=self.source_paths.copy();changed=self.pending_paths & paths
			self.pending_paths.clear()
			if changed:
				baselines={tab.document.path:tab.document.original_bytes for tab in self.app.tabs}
				from tyx.ui.completion_dispatch import watch_completion
				self.future=(self.pool.submit(self.observer.scan,paths,self.known_signatures(changed),changed=changed),baselines)
				watch_completion(self.app,self.future[0],lambda result:self.wake())

	def forget(self,tab: DocumentTab) -> None:
		"""Release callbacks and document references for a closed tab immediately.

		Parameters
		----------
		tab : DocumentTab
			Document tab whose resources or lifecycle are being updated.
		"""
		for future,(owner,_,_) in list(self.actions.items()):
			if owner is tab:
				future.cancel();del self.actions[future]

	def close(self) -> None:
		"""Close the external files and release its resources."""
		if self.closed:return
		self.closed=True
		self.events.close()
		if self.timer is not None:self.app.after_cancel(self.timer);self.timer=None
		if self.subscription_timer is not None:self.app.after_cancel(self.subscription_timer);self.subscription_timer=None
		self.pending_paths.clear()
		self.app.unbind('<FocusIn>',self.focus_binding)
		for timer in self.deliveries:self.app.after_cancel(timer)
		self.deliveries.clear()
		self.actions.clear();self.future=None
		# No Tk objects or callbacks enter the worker; shutdown never waits on a slow share.
		self.pool.shutdown(wait=False,cancel_futures=True)


__all__ = ['CONFLICT_LINES', 'DiskSnapshot', 'ExternalFiles', 'FileObserver', 'MergePart', 'has_conflicts', 'merge_parts', 'merge_text', 'read_snapshot', 'signature']
