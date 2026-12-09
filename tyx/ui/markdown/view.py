"""Markdown uses the shared editor, file lifecycle and per-pane toolbar."""
from __future__ import annotations
from tyx.ui.workspace.view import DocumentView
from tyx.ui.markdown.editor import MarkdownText


class MarkdownView(DocumentView):
	editor_type=MarkdownText
	typst_commands=False
	supports_source_mode=True
	supports_references=False

	def insert_heading(self) -> None:
		"""Insert the heading."""
		self.insert_text('\n# Heading\n')

	def insert_table(self) -> None:
		"""Insert the table."""
		self.insert_text('\n| Column 1 | Column 2 |\n| --- | --- |\n| Value | Value |\n')
