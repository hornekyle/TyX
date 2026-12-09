"""Plain UTF-8 archive members share the existing undo and save model."""
from tyx.core.document import Document
from tyx.core.syntax import Index


class PlainDocument(Document):
	syntax='text'

	def build_index(self) -> Index:
		"""Return empty markup metadata for literal text.

		Returns
		-------
		Index
			Empty navigation and folding metadata.
		"""
		return Index('')
