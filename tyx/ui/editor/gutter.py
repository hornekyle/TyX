"""Source line numbers aligned with Tk's actual display-line geometry."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText


from bisect import bisect_right
import tkinter as tk
import re
from tkinter import font, ttk
from tyx.ui.editor.scrolling import install_wheel_routing
from tyx.ui.editor.colors import palette, color_widget


def edited_line_starts(starts: list[int], start: int, end: int, value: str) -> list[int]:
	"""Shift a single edited range without scanning the unchanged document.

	Parameters
	----------
	starts : list of int
		Sorted source offsets of existing logical line starts.
	start : int
		Inclusive Python character offset where scanning or editing begins.
	end : int
		Exclusive Python character offset where the source range ends.
	value : str
		Input value to decode or validate.

	Returns
	-------
	list of int
		Updated sorted line-start offsets.
	"""
	delta = len(value) - (end - start)
	return (starts[:bisect_right(starts, start)]
		+ [start + match.end() for match in re.finditer('\n', value)]
		+ [offset + delta for offset in starts[bisect_right(starts, end):]])


class LineNumbers(tk.Canvas):
	"""Draw a gutter without inserting text into the document.

	Parameters
	----------
	master : tkinter.Misc
		Parent of both the gutter and document editor.
	editor : WritingText
		Editor providing source-to-widget position mapping.
	"""

	def __init__(self, master: tk.Misc, editor: WritingText) -> None:
		"""Initialize the line numbers.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		editor : WritingText
			Text editor that owns the source-to-display projection.
		"""
		background = palette(master)["gutter_background"]
		super().__init__(master, width=38, height=1, background=background, highlightthickness=0, takefocus=False)
		color_widget(self, background="gutter_background")
		self.editor = editor
		self.wheel_editor = editor
		self.pending = None
		self.number_font = font.Font(font=editor.cget("font"))
		for event in ("<Configure>", "<Expose>", "<<ProjectionChanged>>", "<<FormattingChanged>>"):
			editor.bind(event, self.schedule, add=True)
		self.bind("<Configure>", self.schedule)
		install_wheel_routing(self)

	def schedule(self, event: tk.Event | None=None) -> None:
		"""Schedule deferred line numbers work without duplicating its timer.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.pending is None:
			self.pending = self.after_idle(self.redraw)

	def redraw(self) -> None:
		"""Draw the line numbers using its current state and dimensions."""
		self.pending = None
		self.editor.app.root_application.references.layout_changed()
		text = self.editor.app.document.text
		if getattr(self, '_numbered_source', None) is not text:
			change = self.editor.app.document.last_edit
			if change is not None and change[0] is getattr(self, '_numbered_source', None) and change[1] is text and len(change[2]) == 1:
				self._line_starts = edited_line_starts(self._line_starts, *change[2][0])
			else:
				self._line_starts = [0]+[match.end() for match in re.finditer('\n', text)]
			self._numbered_source = text
		line_starts = self._line_starts
		width = self.number_font.measure(str(len(line_starts))) + 18
		if int(self.cget("width")) != width:
			self.configure(width=width)
		ascent = self.number_font.metrics("ascent")
		rows = []
		index = self.editor.index("@0,0")
		while True:
			info = self.editor.dlineinfo(index)
			if info is None:
				break
			# A wrapped continuation has no extra source line number.
			if self.editor.compare(index, "==", f"{index} linestart"):
				number = str(bisect_right(line_starts, self.editor.source_offset(index)))
				y = info[1] + info[4] - ascent
				rows.append((number, y))
			next_index = self.editor.index(f"{index} +1 lines linestart")
			if self.editor.compare(next_index, "<=", index):
				break
			index = next_index

		color = palette(self)['gutter_foreground']
		state = (width, tuple(sorted(self.number_font.actual().items())), color, tuple(rows))
		if getattr(self, '_drawn_state', None) == state: return
		self.delete('all')
		for number, y in rows:
			self.create_text(width - 8, y, text=number, anchor='ne', font=self.number_font, fill=color, tags='line_number')
		self._drawn_state = state

	def destroy(self) -> None:
		"""Destroy the line numbers and release its resources."""
		if self.pending is not None:
			self.after_cancel(self.pending)
			self.pending = None
		if hasattr(self, "number_font"):
			del self.number_font
		super().destroy()
