"""Editor-host sessions for staged caption and body source fragments."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import Iterable, TYPE_CHECKING

from tyx.services.rendering import Request
from tyx.ui.editor.autosize import AutoFitText
from tyx.ui.editor.editing import ComponentController, EditorController
from tyx.ui.editor.gutter import LineNumbers
from tyx.ui.editor.text import WritingText

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	from tyx.services.rendering import Renderer
	from tyx.ui.components.blocks import InlineBlock


class FragmentSession(ComponentController):
	"""The same writing editor, scoped to a staged caption or body fragment.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	owner : InlineBlock
		Containing staged block editor that receives size and edit
		notifications.
	span : Span
		Half-open source range of the component or field.
	"""

	def __init__(self, master: tk.Misc, owner: InlineBlock, span: Span) -> None:
		self.editing = EditorController(self)
		self.owner = owner
		self.root_application = owner.app.root_application
		self.document_tab = owner.app.document_tab
		self.document = owner.app.document.fragment(span, transparent_indent=True)
		self.status = self.root_application.status
		self.draft = None
		self.editing_span = None
		self.preview_bindings, self.requests = [], []
		self.fragment_width = max(24, getattr(owner.app, "fragment_width", 72) - 12)
		self.source_mode = owner.source_mode
		self.frame = ttk.Frame(master)
		self.frame.editor_session = self
		self.frame.pack(fill="both", expand=True)
		self.toolbar_buttons = {}
		body = ttk.Frame(self.frame)
		body.pack(fill="both", expand=True)
		self.editor = WritingText(body, self, width=self.fragment_width, height=2, font=self.document_tab.fonts["text"], padx=5, pady=3)
		self.frame.wheel_editor = self.editor
		self.gutter = LineNumbers(body, self.editor)
		self.gutter.pack(side="left", fill="y")
		self.auto_height = AutoFitText(self.editor, self.owner.schedule_layout)
		def scroll(first: str, last: str) -> None:
			self.auto_height.schedule()
			self.gutter.schedule()
		self.editor.configure(yscrollcommand=scroll)
		self.editor.pack(fill="both", expand=True)
		self.editor.bind("<Control-Return>", lambda e: owner.apply())
		self.editor.bind("<Escape>", self.escape)
		self.changed(0)

	def toggle_source(self) -> None:
		self.owner.toggle_source()

	@property
	def root_path(self) -> str:
		return self.document_tab.root_path

	@property
	def renderer(self) -> Renderer:
		return self.root_application.renderer

	def changed(self, cursor: int=0) -> None:
		fast = self.editor.project(cursor)
		self.adjust_height()
		if not fast: self.queue_rendering()
		if self.document.code_context_edit:self.root_application.workspace_controller.schedule_code_previews()

	def adjust_height(self) -> None:
		"""Refit the entire fragment after editing or changing nested components."""
		self.auto_height.schedule()

	def queue_rendering(self, extra: Iterable[Request]=()) -> None:
		self.root_application.queue_rendering(extra)

	def document_break_group(self) -> None:
		self.document._group = None

	def undo(self) -> str:
		return self.undo_local()

	def redo(self) -> str:
		return self.undo_local(True)

	def escape(self, event: tk.Event | None=None) -> str:
		if self.draft is not None:
			return self.cancel_equation()
		return self.owner.cancel()

	def pick_reference(self) -> str:
		self.editor.focus_set()
		return self.root_application.pick_reference()

