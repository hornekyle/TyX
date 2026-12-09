"""Coalesced repainting of text viewports containing native child windows."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText
	import tkinter
	import tkinter as tk


from tkinter import Toplevel


def intersect(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> tuple[int, int, int, int] | None:
	"""Return the intersect for the painting.

	Parameters
	----------
	first : tuple[int, int, int, int]
		First value or interval in the operation.
	second : tuple[int, int, int, int]
		Second used by this operation.

	Returns
	-------
	tuple[int, int, int, int] | None
		The intersect for the painting.
	"""
	box = (max(first[0], second[0]), max(first[1], second[1]), min(first[2], second[2]), min(first[3], second[3]))
	return box if box[2] > box[0] and box[3] > box[1] else None


def bounds(widget: tkinter.Widget) -> tuple[int, int, int, int]:
	"""Return the bounds for the painting.

	Parameters
	----------
	widget : tkinter.Widget
		Widget to configure, inspect or associate with the operation.

	Returns
	-------
	tuple[int, int, int, int]
		The bounds for the painting.
	"""
	x, y = widget.winfo_rootx(), widget.winfo_rooty()
	return x, y, x+widget.winfo_width(), y+widget.winfo_height()


def visible_bounds(widget: tk.Widget) -> tuple[int, ...] | None:
	"""Clip a native child to its ancestors, including enclosing text views.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.

	Returns
	-------
	tuple of int or None
		Clipped screen rectangle, or no rectangle when the widget is not
		visible.
	"""
	box = bounds(widget)
	toplevel = widget.winfo_toplevel()
	if widget is toplevel:
		return box
	parent = widget.master
	while parent is not None and box:
		box = intersect(box, bounds(parent))
		if parent is toplevel:
			break
		parent = parent.master
	return box


def expose(widget: tk.Widget, box: tuple[int, ...]) -> None:
	"""Invalidate pixels without hiding, resizing, or replacing the widget.

	Parameters
	----------
	widget : tkinter.Widget
		Native child whose visible region should receive an Expose event.
	box : tuple of int
		Visible rectangle as screen coordinates ``(left, top, right,
		bottom)``.
	"""
	left, top = widget.winfo_rootx(), widget.winfo_rooty()
	widget.event_generate("<Expose>", x=box[0]-left, y=box[1]-top, width=box[2]-box[0], height=box[3]-box[1], when="now")


class ViewportPaint:
	"""Repair scroll-copy damage once per idle turn, in the visible area only.

	Parameters
	----------
	editor : WritingText
		Document editor providing source-to-widget position mapping.
	"""

	def __init__(self, editor: WritingText) -> None:
		"""Initialize the viewport paint.

		Parameters
		----------
		editor : WritingText
			Text editor that owns the source-to-display projection.
		"""
		self.editor = editor
		self.timer = None

	def request(self) -> None:
		"""Request the viewport paint."""
		if not self.editor.winfo_ismapped():
			return
		box = visible_bounds(self.editor)
		if not box:
			return
		# Invalidate before Tk's queued DisplayText operation can copy stale
		# pixels from regions previously occupied by embedded native windows.
		expose(self.editor, box)
		if self.timer is None:
			self.timer = self.editor.after_idle(self.paint)

	def paint(self) -> None:
		"""Paint the viewport paint."""
		self.timer = None
		if not self.editor.winfo_exists() or not self.editor.winfo_ismapped():
			return
		box = visible_bounds(self.editor)
		if box:
			self.paint_children(self.editor, box)

	def paint_children(self, parent: tkinter.Misc, clip: tuple[int, ...]) -> None:
		"""Paint the children.

		Parameters
		----------
		parent : tkinter.Misc
			Parent widget or controller that owns the created resource.
		clip : tuple[int, ...]
			Clip used by this operation.
		"""
		for widget in parent.winfo_children():
			if isinstance(widget, Toplevel) or getattr(widget,'is_menu_model',False) or not widget.winfo_ismapped():
				continue
			box = intersect(clip, bounds(widget))
			if box:
				expose(widget, box)
				self.paint_children(widget, box)

	def close(self) -> None:
		"""Close the viewport paint and release its resources."""
		if self.timer is not None:
			self.editor.after_cancel(self.timer)
			self.timer = None
