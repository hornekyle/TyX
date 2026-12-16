"""Staged equation source editing and cached preview presentation."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from tyx.core.document import Document
from tyx.core.syntax import Index
from tyx.services.rendering import Request
from tyx.ui.components.layout import component_content_width, component_line_width, track_component_position
from tyx.ui.editor.autosize import AutoFitText
from tyx.ui.editor.colors import text_options, color_equation_box
from tyx.ui.editor.completion import LatexCompletion, EmojiCompletion
from tyx.ui.editor.highlighting import highlight_commands, highlight_raw
from tyx.ui.editor.tabulation import apply_tabs
from tyx.ui.icons import IconButton

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	from tyx.ui.editor.contracts import EditorContext


class InlineEquation(ttk.Frame):
	"""An equation source draft, kept separate until explicitly applied.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	span : Span
		Half-open source range of the component or field.
	"""

	def __init__(self, master: tk.Misc, app: EditorContext, span: Span) -> None:
		"""Initialize the inline equation.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		app : EditorContext
			Application or editor controller that owns the operation.
		span : Span
			Half-open source range identifying the affected construct.
		"""
		super().__init__(master, padding=3, relief="groove")
		self.app, self.span = app, span
		value = app.document.text[span.start:span.end]
		self.display_equation = len(value) > 2 and value[1].isspace() and value[-2].isspace()
		self.layout_timer = None
		self.content = ttk.Frame(self)
		self.content.pack(fill="both", expand=True)
		self.pack_propagate(False)
		self.key = None
		self.preview_request = None
		self.result = None
		self.timer = None
		self.code = tk.Text(self.content, width=55, height=2, undo=True, maxundo=Document.MAX_HISTORY_STEPS, wrap="word", font=app.document_tab.fonts["code"], **text_options(master))
		apply_tabs(self.code)
		self.code.pack(fill="x", pady=2)
		self.code.insert("1.0", app.document.text[span.start:span.end])
		self.code.editor_session = app
		from tyx.ui.editor.menu import EditorMenu
		EditorMenu(self.code, app)
		self.code.edit_modified(False)
		self.highlight_source()
		self.code.bind("<<Modified>>", self.modified)
		self.code_auto_height = AutoFitText(self.code, self.schedule_layout)
		self.code.configure(yscrollcommand=lambda *args: self.code_auto_height.schedule())
		self.code.bind("<Control-Return>", lambda e: self.apply())
		self.code.bind("<Escape>", lambda e: app.cancel_equation())
		self.code.completion = LatexCompletion(self.code)
		self.code.emoji_completion = EmojiCompletion(self.code)
		self.preview_frame=ttk.Frame(self.content)
		self.preview_frame.pack(anchor="w",pady=2)
		self.preview_fill='none'
		self.preview = ttk.Label(self.preview_frame, text="Rendering preview…", wraplength=430)
		self.preview.pack()
		color_equation_box(self.preview_frame,self.preview,self.display_equation)
		self.action_row=ttk.Frame(self.content)
		self.action_row.pack(fill="x");self.action_row.columnconfigure(0,weight=1)
		self.heading=ttk.Label(self.action_row,text="Equation source · Ctrl+Enter to apply · Escape to cancel")
		self.heading.grid(row=0,column=0,sticky="w")
		apply_button=IconButton(self.action_row,text="Apply",command=self.apply)
		apply_button.grid(row=0,column=1)
		cancel_button=IconButton(self.action_row,text="Cancel",command=app.cancel_equation)
		cancel_button.grid(row=0,column=2,padx=(5,0))
		self.action_controls=(apply_button,cancel_button)
		self.layout_binding = master.bind("<Configure>", self.schedule_layout, add=True)
		self.content.bind("<Configure>", self.schedule_layout, add=True)
		self.preview.bind("<Configure>", self.schedule_layout, add=True)
		self.bind("<Configure>", lambda event:app.invalidate_layout(), add=True)
		track_component_position(self,self.schedule_layout)
		self.schedule_layout()
		if not self.use_cached_preview(self.app.equation_request(self.span,value)):
			self.timer = self.after(150, self.request_preview)

	def schedule_layout(self, event: tk.Event | None=None) -> None:
		"""Schedule the layout.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.layout_timer is None:
			self.layout_timer = self.after_idle(self.fit_to_editor)

	def fit_to_editor(self) -> None:
		"""Fit the to editor."""
		self.layout_timer = None
		self.app.root_application.references.layout_changed()
		available = component_content_width(self.master,self)
		fill='x' if self.display_equation else 'none'
		if self.preview_fill!=fill:
			self.preview_frame.pack_configure(fill=fill);self.preview_fill=fill
		if self.display_equation:
			width = component_line_width(self.master,self)
		else:
			label_font=self.heading.cget('font') or ttk.Style(self).lookup('TLabel','font') or 'TkDefaultFont'
			heading_width=int(self.tk.call('font','measure',label_font,self.heading.cget('text')))+sum(control.winfo_reqwidth() for control in self.action_controls)+10
			natural=max(self.code.winfo_reqwidth(),heading_width,self.preview.winfo_reqwidth())+8
			width=min(available,natural)
		heading_wrap=max(40,width-26-sum(control.winfo_reqwidth() for control in self.action_controls)-10) if self.display_equation or natural>available else 0
		preview_wrap=max(40,width-26 if self.display_equation else min(430,width-26))
		if int(self.heading.cget('wraplength') or 0)!=heading_wrap:self.heading.configure(wraplength=heading_wrap)
		if int(self.preview.cget('wraplength') or 0)!=preview_wrap:self.preview.configure(wraplength=preview_wrap)
		height = self.content.winfo_reqheight() + 8
		if int(self.cget("width")) != width or int(self.cget("height")) != height:
			self.configure(width=width, height=height)

	def source_index(self, value: str) -> Index:
		"""Reuse one syntax analysis until the equation source changes.

		Parameters
		----------
		value : str
			Current equation editor source.

		Returns
		-------
		Index
			Cached syntax analysis for this exact source.
		"""
		if getattr(self,'_analysis_source',None)!=value:
			self._analysis_source=value;self._analysis_index=Index(value)
		return self._analysis_index

	def highlight_source(self) -> None:
		"""Share the current analysis between command, raw and comment tags."""
		value=self.value;index=self.source_index(value)
		highlight_commands(self.code,value,index.commands)
		highlight_raw(self.code,value,index)

	def update_width_mode(self) -> None:
		"""Update the width mode."""
		value = self.value
		index = self.source_index(value)
		if len(index.equations) != 1 or index.equations[0].start != 0 or index.equations[0].end != len(value):
			return
		display = len(value) > 2 and value[1].isspace() and value[-2].isspace()
		if display != self.display_equation:
			self.display_equation = display
			color_equation_box(self.preview_frame,self.preview,display)
			self.pack_propagate(False)
		self.schedule_layout()

	def modified(self, event: tk.Event | None=None) -> None:
		"""Handle edits to the current source field.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.code.edit_modified():
			self.code.edit_modified(False)
			# The displayed result remains owned while the edited source waits
			# for debounce. Unrelated render queues must not submit the old request.
			self.key=self.preview_request=None
			if self.timer is not None:self.after_cancel(self.timer)
			self.timer = self.after(300, self.request_preview)

	@property
	def value(self) -> str:
		"""Return the value for the inline equation.

		Returns
		-------
		str
			The value for the inline equation.
		"""
		return self.code.get("1.0", "end-1c")

	def use_cached_preview(self, request: Request) -> bool:
		"""Adopt a matching render and existing Tk image before showing the editor.

		Parameters
		----------
		request : Request
			Source, context, zoom, font and palette identity to reuse.

		Returns
		-------
		bool
			Whether a cached render was displayed synchronously.
		"""
		result=self.app.root_application.adopt_equation_preview(self.preview,request,self.app.document_tab,self.app.preview_bindings)
		if result is None:return False
		self.key=request.key;self.preview_request=request;self.result=result
		return True

	def request_preview(self) -> None:
		"""Request the preview."""
		if self.code.edit_modified():self.modified()
		if self.timer is not None:self.after_cancel(self.timer)
		self.timer = None
		self.highlight_source()
		self.update_width_mode()
		value = self.value
		index = self.source_index(value)
		if len(index.equations) != 1 or index.equations[0].start != 0 or index.equations[0].end != len(value):
			self.key, self.result, self.preview_request = None, None, None
			self.app.root_application.clear_equation_preview(self.preview,"Enter one equation including its $ delimiters. Use Source view for other constructs.")
			return
		request = self.app.equation_request(self.span, value)
		if self.use_cached_preview(request):return
		self.key = request.key
		self.preview_request = request
		# Keep the last rendered image visible until its replacement is ready.
		if not self.preview.cget('image'):
			self.preview.configure(text="Rendering preview…")
		self.app.queue_rendering()

	def apply(self, *, require_preview: bool=True) -> str:
		"""Apply the inline equation.

		Parameters
		----------
		require_preview : bool, optional
			Require successful equation previews for manual Apply actions.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if require_preview:
			if self.timer:
				self.after_cancel(self.timer)
				self.request_preview()
			request = self.app.equation_request(self.span, self.value)
			result = self.app.root_application.render_result(request.key) if self.key == request.key else None
			if result is None or result.error:
				self.app.status.set("Correct the equation or wait for its preview, then apply again. Escape cancels.")
				return "break"
		start, end = self.span.start, self.span.end
		value = self.value
		self.app.document.replace(start, end, value, start)
		self.app.draft = None
		self.app.changed(start + len(value))
		self.app.editor.focus_set()
		return "break"

	def focus_editor(self) -> None:
		"""Focus the editor."""
		self.app.root_application.last_session = self.app
		self.code.focus_set()
		self.code.mark_set("insert", "1.1" if self.value=="$$" else "end-1c")
		root = self.app.root_application
		root.queue_reveal(self.code)

	def destroy(self) -> None:
		"""Destroy the inline equation and release its resources."""
		if self.layout_timer is not None:
			self.after_cancel(self.layout_timer)
			self.layout_timer = None
		if self.master.winfo_exists():
			self.master.unbind("<Configure>", self.layout_binding)
		if self.timer:
			self.after_cancel(self.timer)
		if hasattr(self.code, "command_font"):
			del self.code.command_font
		super().destroy()
