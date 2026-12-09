"""Open-document membership and active-pane state without widget construction."""
from __future__ import annotations

from pathlib import Path
from typing import Generic
from tyx.application.view_contracts import ViewT
from tyx.application.documents import DocumentSession


class DocumentWorkspace(Generic[ViewT]):
	def __init__(self) -> None:
		self.documents: list[DocumentSession[ViewT]] = []
		self.active_document: DocumentSession[ViewT] | None = None
		self.active_view: ViewT | None = None
		self.next_identity = 0

	def add(self, session: DocumentSession[ViewT]) -> None:
		if session in self.documents: raise ValueError('The document is already open.')
		self.documents.append(session)

	def remove(self, session: DocumentSession[ViewT]) -> None:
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
		return next((session for session in self.documents if session.document.path == path), None)
