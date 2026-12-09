"""Markdown uses the shared byte-preserving save and undo model."""
from __future__ import annotations
from tyx.core.document import Document
from tyx.core.syntax import Index
from tyx.core.markdown.index import MarkdownIndex


class MarkdownDocument(Document):
	syntax='markdown'

	def build_index(self) -> Index:
		"""Build the index.

		Returns
		-------
		Index
			Value produced by the requested operation.
		"""
		return MarkdownIndex(self.text)
