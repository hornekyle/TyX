"""Raw-code argument editing shared by figures and custom commands."""
from __future__ import annotations
from bisect import bisect_right
import re
import tkinter as tk
from tkinter import ttk
from tyx.core.document import Document
from tyx.core.syntax import Index
from tyx.ui.editor.autosize import AutoFitText
from tyx.ui.editor.colors import text_options
from tyx.ui.editor.completion import LatexCompletion, EmojiCompletion
from tyx.ui.editor.highlighting import highlight_commands, highlight_labels
from tyx.ui.editor.formatting import FORMATTING_DELAY_MS
from tyx.ui.editor.tabulation import apply_tabs


class ArgumentField:
	"""Shared raw-code argument editor for figures and configured commands."""

	def setup_arguments(self, value: str, title: str="Arguments (Typst code, without outer parentheses)") -> None:
		"""Return the setup arguments for the argument field.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.
		title : str, optional
			Title shown for the dialog, document or navigation item.
		"""
		self.arguments_highlight_timer: str | None = None
		field = ttk.LabelFrame(self.content, text=title, padding=1)
		field.pack(fill="x", pady=1)
		self.arguments_text = tk.Text(field, height=2, width=40, wrap="word", undo=True, maxundo=Document.MAX_HISTORY_STEPS, font=self.app.document_tab.fonts["code"], padx=5, pady=3, **text_options(field))
		self.arguments_text.pack(fill="x")
		from tyx.core.content_layout import ContentLayout
		self.arguments_layout = ContentLayout(value)
		self.arguments_text.insert("1.0", self.arguments_layout.text)
		self.arguments_text.edit_reset()
		self.arguments_text.edit_modified(False)
		self.highlight_arguments()
		apply_tabs(self.arguments_text)
		self.arguments_text.bind("<<Modified>>", self.arguments_modified)
		self.arguments_auto_height = AutoFitText(self.arguments_text, self.schedule_layout)
		self.arguments_text.configure(yscrollcommand=lambda *args: self.arguments_auto_height.schedule())
		self.arguments_text.editor_session = self.app
		from tyx.ui.editor.menu import EditorMenu
		EditorMenu(self.arguments_text, self.app)
		from tyx.ui.editor.completion import LabelCompletion
		self.arguments_text.label_completion=LabelCompletion(self.arguments_text,self.app,code=True)
		self.arguments_text.completion=LatexCompletion(self.arguments_text)
		self.arguments_text.emoji_completion=EmojiCompletion(self.arguments_text)
		self.arguments_text.bind("<Control-Return>", lambda e: self.apply())
		self.arguments_text.bind("<Escape>", lambda e: self.cancel())
		self.arguments_text.bind("<Control-z>", lambda e: self.undo_arguments())
		self.arguments_text.bind("<Control-y>", lambda e: self.undo_arguments(True))
		self.arguments_text.bind("<Control-Shift-Z>", lambda e: self.undo_arguments(True))

	def arguments_modified(self, event: tk.Event | None=None) -> None:
		"""Handle edits to the arguments.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.arguments_text.edit_modified():
			self.arguments_text.edit_modified(False)
			if self.arguments_highlight_timer is not None:self.app.root_application.after_cancel(self.arguments_highlight_timer)
			self.arguments_highlight_timer=self.app.root_application.after(FORMATTING_DELAY_MS,self.highlight_arguments)

	def highlight_arguments(self) -> None:
		"""Share one code index and line map across argument-field decorations."""
		self.arguments_highlight_timer=None
		if not self.arguments_text.winfo_exists():return
		source=self.arguments_text.get('1.0','end-1c')
		index=Index(source,code=True)
		starts=[0]+[match.end() for match in re.finditer('\n',source)]
		def position(offset: int) -> str:
			"""Return the position for the highlight arguments.

			Parameters
			----------
			offset : int
				Python character offset in the source text.

			Returns
			-------
			str
				The position for the highlight arguments.
			"""
			line=bisect_right(starts,offset)
			column=self.arguments_text.tk.call('string','length',source[starts[line-1]:offset])
			return f'{line}.{column}'
		highlight_commands(self.arguments_text,source,index.commands,position,code=True)
		highlight_labels(self.arguments_text,source,index,position,code=True)

	def undo_arguments(self, redo: bool=False) -> str:
		"""Undo the arguments.

		Parameters
		----------
		redo : bool, optional
			Whether to enable redo for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		try:
			(self.arguments_text.edit_redo if redo else self.arguments_text.edit_undo)()
		except tk.TclError:
			pass
		return "break"

	def navigate_arguments(self, offset: int, end: int | None=None) -> None:
		"""Navigate the arguments.

		Parameters
		----------
		offset : int
			Python character offset in the source text.
		end : int | None, optional
			Exclusive end of the affected range.
		"""
		widget = self.arguments_text
		text = widget.get("1.0", "end-1c")
		def index(value: int) -> str:
			"""Index the navigate arguments.

			Parameters
			----------
			value : int
				Value to validate, assign or convert.

			Returns
			-------
			str
				Text produced by the requested lookup, conversion or formatting.
			"""
			local = self.arguments_layout.display_offset(value)
			return f"1.0+{widget.tk.call('string', 'length', text[:local])}c"
		first = index(offset)
		widget.mark_set("insert", first)
		widget.mark_set(widget.tk.call("::tk::TextAnchor", widget._w), first)
		widget.tag_remove("sel", "1.0", "end")
		if end is not None:
			widget.tag_add("sel", first, index(end))
		widget.see("insert")
		widget.focus_set()
		self.app.root_application.last_session = self.app
		self.app.root_application.queue_reveal(widget)

	def destroy(self) -> None:
		"""Destroy the argument field and release its resources."""
		if self.arguments_highlight_timer is not None:
			self.app.root_application.after_cancel(self.arguments_highlight_timer)
			self.arguments_highlight_timer=None
		if hasattr(self.arguments_text, "command_font"):
			del self.arguments_text.command_font
		super().destroy()
