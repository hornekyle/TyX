"""PDF document tabs reuse workspace identity, pane splitting and lifecycle."""
from __future__ import annotations
from tkinter import ttk
from tyx.services.pdf import PdfService, PdfBookmark
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.panels.navigation import NavigationPanel
from tyx.ui.workspace.canvas_view import CanvasView
from tyx.ui.pdf.pane import PdfPane

class PdfView(CanvasView):
	typst_commands=False
	supports_source_mode=False
	supports_references=False
	def create_viewer(self, parent: ttk.Frame) -> PdfPane:
		"""Construct the PDF pane for the shared canvas-view lifecycle.

		Parameters
		----------
		parent : tkinter.ttk.Frame
			Viewer body.

		Returns
		-------
		PdfPane
			Read-only PDF canvas.
		"""
		backend=self.session.backend
		if not isinstance(backend,PdfService):raise ValueError('A PDF view requires a PDF backend.')
		self.pdf_pane=PdfPane(parent,self,backend)
		return self.pdf_pane

	def populate_outline(self, panel: NavigationPanel) -> bool:
		"""Populate the outline.

		Parameters
		----------
		panel : NavigationPanel
			Dockable panel to update or inspect.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		service=self.pdf_pane.service;info=service.info
		self.pdf_pane.outline_state=(service.version,service.error)
		panel.populate_bookmarks(self.document.path,info.bookmarks if info else (),self.navigate_bookmark,loading=info is None and not service.error,error=service.error if info is None else '')
		return True

	def navigate_bookmark(self, bookmark: PdfBookmark) -> None:
		"""Navigate the bookmark.

		Parameters
		----------
		bookmark : PdfBookmark
			Bookmark used by this operation.
		"""
		if bookmark.page is None:
			self.root_application.status.set('This bookmark does not point to a page in this PDF.');return
		self.pdf_pane.go(bookmark.page,bookmark.position)
		self.focus_editor()

