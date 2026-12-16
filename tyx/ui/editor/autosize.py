"""Fit editable Text widgets to all display lines and embedded components."""
from __future__ import annotations
from typing import Callable


import math
import tkinter as tk
from tkinter import font


def fit_text_height(widget: tk.Widget) -> bool:
	"""Fit all content plus one spare line; return whether height changed.

	Tk's updated pixel count includes wrapping, mixed font sizes, images and
	embedded editors. Defer measurement until a real width is available so an
	off-screen widget's initial one-pixel width cannot create huge requests.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.

	Returns
	-------
	bool
		Whether the requested text-widget height changed.
	"""
	if not widget.winfo_exists() or widget.winfo_width() <= 1:
		return False
	linespace = max(1, font.Font(root=widget, font=widget.cget('font')).metrics('linespace'))
	pixels = int(widget.tk.call(widget._w, 'count', '-update', '-ypixels', '1.0', 'end'))
	height = max(1, math.ceil(pixels / linespace)) + 1
	changed = int(widget.cget('height')) != height
	if changed: widget.configure(height=height)
	if widget.yview()[0] != 0: widget.yview_moveto(0)
	return changed


class AutoFitText:
	"""Debounce resizing after edits, wrapping, projection and font changes.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	on_resize : callable
		Zero-argument callback that refits the containing component.
	"""

	def __init__(self, widget: tk.Widget, on_resize: Callable[..., None]) -> None:
		"""Initialize the auto fit text.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		on_resize : Callable[..., None]
			On resize used by this operation.
		"""
		self.widget, self.on_resize = widget, on_resize
		self.timer = None
		self.closed = False
		self.dirty = False
		self.measuring = False
		for event in ('<<Modified>>', '<<ProjectionChanged>>', '<<FormattingChanged>>', '<<ThemeChanged>>', '<Configure>'):
			widget.bind(event, self.schedule, add=True)
		widget.bind('<Destroy>', self.destroyed, add=True)
		self.schedule()

	def schedule(self, event: tk.Event | None=None) -> None:
		"""Queue one measurement after the pending text/geometry changes settle.

		Parameters
		----------
		event : tkinter.Event, optional
			Tk event that triggered this callback.
		"""
		if self.closed:return
		self.dirty=True
		if self.timer is None and not self.measuring:
			self.timer = self.widget.after_idle(self.fit)

	def fit(self) -> None:
		"""Measure at the current width and propagate a changed height upward."""
		self.timer = None
		if self.closed: return
		self.dirty=False;self.measuring=True
		try:changed = fit_text_height(self.widget)
		finally:self.measuring=False
		if self.widget.winfo_width() <= 1:return
		if changed or abs(self.widget.winfo_height() - self.widget.winfo_reqheight()) > 2:
			# Let pack propagate the new request through caption/body frames
			# before the fixed-size outer component measures its content.
			self.timer = self.widget.after(1, self.notify_owner)
		elif self.dirty:self.schedule()

	def notify_owner(self) -> None:
		"""Resize the containing component after geometry propagation settles."""
		self.timer = None
		if self.closed:return
		self.on_resize()
		# Do not schedule another measurement unless an edit or geometry
		# event actually arrived while the owner callback was pending.
		if self.dirty:self.schedule()

	def destroyed(self, event: tk.Event) -> None:
		"""Cancel this widget's pending measurement before its Tcl command vanishes.

		Parameters
		----------
		event : tkinter.Event
			Tk event that triggered this callback.
		"""
		if event.widget is self.widget: self.close()

	def close(self) -> None:
		"""Stop deferred resizing; safe to call during recursive destruction."""
		if self.closed: return
		self.closed = True
		if self.timer is not None:
			try: self.widget.after_cancel(self.timer)
			except tk.TclError: pass
			self.timer = None
