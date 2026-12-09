"""Open-document membership and active-pane state without widget construction."""
from __future__ import annotations

from pathlib import Path
from typing import Generic
from tyx.application.view_contracts import ViewT
from tyx.application.documents import DocumentSession


class DocumentWorkspace(Generic[ViewT]):
	def __init__(self) -> None:
		"""Initialize the document workspace."""
		self.documents: list[DocumentSession[ViewT]] = []
		self.active_document: DocumentSession[ViewT] | None = None
		self.active_view: ViewT | None = None
		self.next_identity = 0

	def add(self, session: DocumentSession[ViewT]) -> None:
		"""Register a document session in the workspace.

		Parameters
		----------
		session : DocumentSession[ViewT]
			Shared document or editing session for this operation.
		"""
		if session in self.documents: raise ValueError('The document is already open.')
		self.documents.append(session)

	def remove(self, session: DocumentSession[ViewT]) -> None:
		"""Remove a document session from the workspace registry.

		Parameters
		----------
		session : DocumentSession[ViewT]
			Shared document or editing session for this operation.
		"""
		self.documents.remove(session)

	def move(self, session: DocumentSession[ViewT], position: int) -> None:
		"""Reorder an open document while preserving its identity and views.

		Parameters
		----------
		session : DocumentSession
			Existing document to move.
		position : int
			New zero-based position, clamped to the open document range.
		"""
		position=max(0,min(position,len(self.documents)-1))
		self.documents.remove(session);self.documents.insert(position,session)

	def find(self, path: Path) -> DocumentSession[ViewT] | None:
		"""Find an existing session for a document path.

		Parameters
		----------
		path : Path
			Filesystem path of the file or directory being processed.

		Returns
		-------
		DocumentSession[ViewT] | None
			Result of the operation, or None when no value is available.
		"""
		return next((session for session in self.documents if session.document.path == path), None)
