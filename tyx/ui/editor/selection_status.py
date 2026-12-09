"""Debounced word counts for the active editor's selected source range."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import types
	import tyx.ui.app


import tkinter as tk
from tyx.ui.editor.text import WritingText
from tyx.core.statistics import word_count


class SelectionStatus:
	def __init__(self, app: tyx.ui.app.Application) -> None:
		"""Initialize the selection status.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		self.app = app
		self.timer = self.widget = self.key = self.count = None
		self.closed = False
		self.text = tk.StringVar(app, value='')
		self.bindings = [(sequence, app.bind_all(sequence, self.schedule, add=True))
			for sequence in ('<<Selection>>', '<FocusIn>', '<<ProjectionChanged>>')]
		self.bindings.append(('<Destroy>', app.bind_all('<Destroy>', self.destroyed, add=True)))

	def schedule(self, event: tk.Event|types.SimpleNamespace|None=None) -> None:
		"""Schedule deferred selection status work without duplicating its timer.

		Parameters
		----------
		event : tk.Event | types.SimpleNamespace | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closed or getattr(self.app, '_closing', False):
			return
		widget = getattr(event, 'widget', None)
		if isinstance(widget, tk.Text) and hasattr(widget, 'editor_session'):
			self.widget = widget
		if self.timer is not None:
			self.app.after_cancel(self.timer)
		self.timer = self.app.after(60, self.update)

	def reset(self) -> None:
		"""Reset the selection status."""
		self.widget = self.key = None
		self.schedule()

	def destroyed(self, event: tk.Event) -> None:
		"""Cancel selection-status updates when the editor is destroyed.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget is self.widget:
			self.reset()

	def update(self) -> None:
		"""Update the selection status."""
		self.timer = None
		if self.closed:
			return
		try:
			sessions = tuple(self.app.sessions())
			widget = self.widget
			if widget is None or not widget.winfo_exists() or not any(widget.editor_session is session for session in sessions):
				widget = self.app.active_session().editor
			self.widget = widget
			ranges = widget.tag_ranges('sel')
			if not ranges or isinstance(widget, WritingText) and not widget.projection_ready:
				self.count = self.key = None
			elif isinstance(widget, WritingText):
				document = widget.app.document
				start, end = widget.selection()
				key = (widget, document, document.revision, document.inline_commands, start, end)
				if key != self.key:
					self.count = word_count(document, start, end)
					self.key = key
			else:
				self.count = 0
				self.key = None
		except tk.TclError:
			self.count = self.key = self.widget = None
		message = '' if self.count is None else f'Selected: {self.count:,} ' + ('word' if self.count == 1 else 'words')
		if self.text.get() != message:
			self.text.set(message)

	def close(self) -> None:
		"""Close the selection status and release its resources."""
		self.closed = True
		if self.timer is not None:
			self.app.after_cancel(self.timer)
			self.timer = None
		for sequence, binding in self.bindings:
			self.app._unbind(('bind', 'all', sequence), binding)
		self.bindings.clear()
		self.widget = self.key = self.text = None
