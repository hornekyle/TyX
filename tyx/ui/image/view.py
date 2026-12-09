"""Image document tabs participate in normal workspace and archive lifecycles."""
from __future__ import annotations
from tkinter import ttk
from typing import TYPE_CHECKING
from tyx.ui.workspace.canvas_view import CanvasView
from tyx.ui.image.pane import ImagePane
from tyx.services.images import ImageService

if TYPE_CHECKING:
	from tyx.ui.panels.navigation import NavigationPanel


class ImageView(CanvasView):
	def create_viewer(self, parent: ttk.Frame) -> ImagePane:
		"""Construct an image canvas with the session's shared image service.

		Parameters
		----------
		parent : tkinter.ttk.Frame
			Viewer body.

		Returns
		-------
		ImagePane
			Read-only image canvas.
		"""
		backend=self.session.backend
		if not isinstance(backend,ImageService):raise ValueError('An image view requires an image backend.')
		self.image_pane=ImagePane(parent,self,backend)
		return self.image_pane

	def populate_outline(self, panel: NavigationPanel) -> bool:
		"""Keep image bytes out of source navigation and indexing.

		Parameters
		----------
		panel : NavigationPanel
			Shared outline panel.

		Returns
		-------
		bool
			True because image documents provide an empty outline.
		"""
		panel.populate([]);self.image_pane.outline_state=(self.image_pane.service.version,self.image_pane.service.error)
		return True
