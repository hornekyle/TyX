"""Shared workspace adapter for read-only, locally zoomed canvas viewers."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import Protocol
from tyx.ui.workspace.view import DocumentView


class CanvasPane(Protocol):
	canvas: tk.Canvas
	def pack(self, **options: object) -> None:
		"""Pack the canvas pane.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		...
	def create_controls(self, toolbar: ttk.Frame) -> None:
		"""Create the controls.

		Parameters
		----------
		toolbar : ttk.Frame
			Toolbar used by this operation.
		"""
		...
	def set_zoom(self, percent: float, *, defer: bool=False) -> None:
		"""Set the zoom.

		Parameters
		----------
		percent : float
			Percent used by this operation.
		defer : bool, optional
			Whether to enable defer for this operation.
		"""
		...


class CanvasView(DocumentView):
	typst_commands=False
	supports_source_mode=False
	supports_references=False

	def create_view_content(self) -> None:
		"""Retain the immutable workspace adapter and present only the canvas."""
		super().create_view_content()
		for child in self.body_frame.winfo_children():child.pack_forget()
		self.viewer=self.create_viewer(self.body_frame);self.viewer.pack(fill='both',expand=True)

	def create_viewer(self, parent: ttk.Frame) -> CanvasPane:
		"""Construct the type-specific canvas pane.

		Parameters
		----------
		parent : tkinter.ttk.Frame
			Pane body containing the viewer.

		Returns
		-------
		CanvasPane
			Viewer supporting focus, controls and local zoom.
		"""
		raise NotImplementedError

	def focus_editor(self) -> None:
		"""Direct workspace focus to the canvas instead of the hidden adapter."""
		self.viewer.canvas.focus_set()

	@property
	def zoom(self) -> int:
		"""Return the local viewer magnification.

		Returns
		-------
		int
			Current scale as a percentage.
		"""
		return getattr(self,'_viewer_zoom',100)

	@zoom.setter
	def zoom(self, value: int) -> None:
		"""Keep magnification local to this view.

		Parameters
		----------
		value : int
			Scale percentage.
		"""
		self._viewer_zoom=value

	def create_view_controls(self, toolbar: ttk.Frame) -> None:
		"""Delegate local controls to the viewer pane.

		Parameters
		----------
		toolbar : tkinter.ttk.Frame
			Shared view-header control slot.
		"""
		self.viewer.create_controls(toolbar)

	def set_view_zoom(self, value: int) -> bool:
		"""Handle generic zoom actions using local viewer controls.

		Parameters
		----------
		value : int
			Desired magnification percentage.

		Returns
		-------
		bool
			True because the viewer consumed the action.
		"""
		self.viewer.set_zoom(value);return True
