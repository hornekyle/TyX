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
import time
import os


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
		self.future = None; self.actions = {}; self.deliveries = set(); self.closed = False; self.next_scan = 0; self.timer = app.after(1000,self.poll)
		self.focus_binding = app.bind('<FocusIn>',lambda event:self.check_now() if event.widget is app else None,add=True)

	def paths(self) -> set[pathlib.Path]:
		"""Return the paths for the external files.

		Returns
		-------
		set[pathlib.Path]
			The paths for the external files.
		"""
		from tyx.core.project import includes
		paths={tab.document.path for tab in self.app.tabs if tab.document.path and tab.document.original_bytes is not None}
		documents=self.app.project_documents
		root=self.app.active_tab.project_entry or self.app.document.path
		archive=self.app.active_tab.session.archive
		root=archive.root if archive is not None else Path(root).parent if root else Path.cwd()
		for doc in documents:
			if doc.path and doc.original_bytes is not None:paths.add(doc.path)
			for _,value in includes(doc):
				if value is None or value.startswith('@') or '\x00' in value:continue
				path=root/value.lstrip('/') if value.startswith('/') else (doc.path.parent if doc.path else root)/value
				resolved=Path(os.path.abspath(path))
				if archive is None or resolved.is_relative_to(archive.root):paths.add(resolved)
		return paths

	def check_now(self) -> None:
		"""Check the now."""
		if self.closed:return
		self.next_scan=0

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
		if self.timer is not None:self.app.after_cancel(self.timer)
		self.timer=self.app.after(50,self.poll)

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
			tracked=self.paths()
			for snapshot in changes:
				if snapshot.path not in tracked:continue
				tab=next((tab for tab in self.app.tabs if tab.document.path==snapshot.path),None)
				if tab is not None and baselines.get(snapshot.path) is not tab.document.original_bytes:
					self.observer.stamps.pop(snapshot.path,None);self.next_scan=0;continue
				self.app.external_file_changed(snapshot)
		if self.future is None and time.monotonic()>=self.next_scan:
			paths=self.paths();baselines={tab.document.path:tab.document.original_bytes for tab in self.app.tabs}
			if paths:self.future=(self.pool.submit(self.observer.scan,paths),baselines)
			self.next_scan=time.monotonic()+1
		self.timer=self.app.after(100 if self.actions or self.future is not None else 1000,self.poll)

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
		if self.timer is not None:self.app.after_cancel(self.timer);self.timer=None
		self.app.unbind('<FocusIn>',self.focus_binding)
		for timer in self.deliveries:self.app.after_cancel(timer)
		self.deliveries.clear()
		self.actions.clear();self.future=None
		# No Tk objects or callbacks enter the worker; shutdown never waits on a slow share.
		self.pool.shutdown(wait=False,cancel_futures=True)


__all__ = ['CONFLICT_LINES', 'DiskSnapshot', 'ExternalFiles', 'FileObserver', 'MergePart', 'has_conflicts', 'merge_parts', 'merge_text', 'read_snapshot', 'signature']
