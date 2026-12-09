"""White, partitioned, read-only document projections for folded blocks."""
from __future__ import annotations
from tyx.ui.editor.editing import EditorController
from tyx.ui.preview.binding import PreviewBinding
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.commands import CustomCommand
	from tyx.core.figures import Figure
	from tyx.core.source_types import Span
	import tyx.core.commands
	import tyx.core.figures
	import tyx.services.rendering
	import tyx.core.syntax


from tyx.ui.editor.tabulation import apply_tabs

import math
import tkinter as tk
from tkinter import font

from tyx.ui.editor.editing import EditorHost as ComponentController
from tyx.ui.components.layout import component_content_width, stacked_requested_height
from tyx.core.document import Document
from tyx.core.content_layout import ContentLayout
from tyx.ui.editor.highlighting import highlight_commands, highlight_labels
from tyx.ui.editor.text import WritingText
from tyx.ui.editor.colors import palette, text_options, color_widget


class ReadOnlyMode:
	def get(self) -> bool:
		return False


class ReadOnlyText(WritingText):
	"""Reuse document projection and highlighting without source mutations.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	session : ReadOnlyPreview
		Read-only controller that routes clicks to the containing staged
		editor.
	**options : dict, optional
		Tk construction/configuration options forwarded to the underlying
		widget.
	"""
	folded_colors = True

	def __init__(self, master: tk.Misc, session: ReadOnlyPreview, **options: Any) -> None:
		super().__init__(master, session, **options)
		self.editor_session = session.owner.editing_session
		self.bind("<Button-1>", session.open_component)
		self.bind("<KeyPress>", lambda e: "break")

	def _proxy(self, command: str, *args: str) -> object:
		if command in ("insert", "delete", "replace"):
			return ""
		return super()._proxy(command, *args)

	def project(self, cursor: int=0) -> None:
		self.raw("configure", "-state", "normal")
		try:
			super().project(cursor)
		finally:
			self.raw("configure", "-state", "disabled")

	def paste(self, event: tk.Event | None=None) -> str:
		return "break"

	def cut(self, event: tk.Event | None=None) -> str:
		return "break"

	def edit_at_cursor(self, event: tk.Event | None=None) -> str | None:
		return self.app.open_component()


class ReadOnlyPreview(ComponentController):
	"""A full-height fragment view with no toolbar, gutter, or edit controls.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	owner : BlockPlaceholder
		Folded component receiving preview sizing and edit requests.
	span : Span, optional
		Original content field to project; omit when supplying literal
		text.
	literal : str, optional
		Literal preview text when no source fragment is supplied.
	code : bool, optional
		Style the literal preview as Typst argument code. Defaults to
		``False``.
	"""
	spell_readonly = True

	def __init__(self, master: tk.Misc, owner: BlockPlaceholder, span: Span | None=None, literal: str | None=None, code: bool=False) -> None:
		self.editing = EditorController(self)
		self.owner = owner
		self.root_application = owner.session.root_application
		self.document_tab = owner.session.document_tab
		self.status = self.root_application.status
		self.document = owner.session.document.fragment(span, transparent_indent=True) if span is not None else Document(literal)
		self.draft = self.editing_span = None
		self.source_mode = ReadOnlyMode()
		self.preview_bindings, self.requests = [], []
		self.timer = None
		self.container = master
		self.target_width = owner.preview_width
		self.last_width = None
		master.pack_propagate(False)
		master.configure(width=self.target_width, height=20)
		options = dict(width=72, height=1, wrap="word", font=self.document_tab.fonts["code" if code else "text"], **text_options(master, folded=True), borderwidth=0, highlightthickness=0, padx=4, pady=2, takefocus=False, insertwidth=0, cursor="hand2")
		if span is not None:
			self.editor = ReadOnlyText(master, self, **options)
			self.editor.project()
		else:
			self.editor = tk.Text(master, **options)
			apply_tabs(self.editor)
			self.editor.editor_session = self
			self.editor.folded_colors = True
			self.editor.insert("1.0", literal)
			if code:
				index=owner.session.document.shared_index(literal,code=True,commands=())
				highlight_commands(self.editor,literal,index.commands,code=True)
				highlight_labels(self.editor,literal,index,code=True)
			self.editor.configure(state="disabled")
			self.editor.bind("<KeyPress>", lambda e: "break")
			self.editor.bind("<Button-1>", self.open_component)
			from tyx.ui.editor.menu import EditorMenu
			EditorMenu(self.editor, self)
		# Explicit pixel geometry also applies while a block is off screen.
		# Packing to an unmapped ancestor can temporarily give Text a 1px
		# width, producing thousands of wrapped lines and enormous pixmaps.
		self.editor.place(x=0, y=0, width=self.target_width, height=20)
		self.editor.configure(yscrollcommand=lambda *args: self.schedule())
		self.editor.bind("<Configure>", self.configured, add=True)
		self.editor.bind("<<ProjectionChanged>>", self.schedule, add=True)
		self.editor.bind("<<ThemeChanged>>", self.schedule, add=True)
		self.schedule()

	def refresh_gutter_font(self) -> None:
		self.schedule()

	def layout_pending(self) -> bool:
		return self.timer is not None

	def invalidate_layout(self) -> None:
		self.schedule()

	@property
	def root_path(self) -> str:
		return self.owner.session.root_path

	def schedule(self, event: tk.Event | None=None) -> None:
		if self.timer is None:
			self.timer = self.editor.after_idle(self.fit)

	def configured(self, event: tk.Event) -> None:
		if event.width != self.last_width:
			self.last_width = event.width
			self.schedule()

	def set_width(self, width: int) -> None:
		if width != self.target_width:
			self.target_width = width
			self.container.configure(width=width)
			self.editor.place_configure(width=width)
			self.schedule()

	def fit(self) -> None:
		self.timer = None
		if not self.editor.winfo_exists():
			return
		if self.editor.winfo_width() != self.target_width:
			# Wait for place's queued geometry update before measuring wrapping.
			self.schedule()
			return
		linespace = max(1, font.nametofont(self.editor.cget("font"), root=self.editor).metrics("linespace"))
		# Force the display-line metrics to update after wrapping or embedded
		# image sizes change; otherwise Tk can report only the visible line.
		pixels = int(self.editor.tk.call(self.editor._w, "count", "-update", "-ypixels", "1.0", "end"))
		height = max(1, math.ceil(pixels / linespace))
		if int(self.editor.cget("height")) != height:
			self.editor.configure(height=height)
		padding = 2 * self.editor.winfo_pixels(self.editor.cget("pady"))
		pixel_height = max(linespace, pixels) + padding
		if int(self.container.cget("height")) != pixel_height:
			self.container.configure(height=pixel_height)
			self.editor.place_configure(height=pixel_height)
		self.owner.schedule_resize()

	def open_component(self, span: tyx.core.syntax.Span|None=None) -> str:
		return self.owner.edit()

	def document_break_group(self) -> None:
		pass

	def undo(self) -> str:
		return "break"

	def redo(self) -> str:
		return "break"

	def make_equation(self, master: WritingText, span: tyx.core.syntax.Span) -> tk.Frame:
		frame = tk.Frame(master)
		color_widget(frame, background="folded_background")
		frame.source_span = span
		label = tk.Label(frame, text="Rendering equation…", borderwidth=0, padx=0, pady=0, cursor="hand2")
		color_widget(label, background="equation_background", foreground="equation_foreground")
		label.pack()
		value=self.document.text[span.start:span.end]
		if len(value)>2 and value[1].isspace() and value[-2].isspace():
			from tyx.ui.components.layout import fit_display_equation
			fit_display_equation(master,frame,label)
		else:
			from tyx.ui.editor.colors import color_equation_box
			color_equation_box(frame,label,False)
		label.bind("<Button-1>", self.open_component)
		request = self.equation_request(span)
		frame.render_request = request
		frame.preview_binding = PreviewBinding(label, request.key, False, request = request)
		return frame

	def release(self) -> None:
		if hasattr(self.editor, 'editor_menu'):self.editor.editor_menu.close()
		if self.timer is not None:
			self.editor.after_cancel(self.timer)
			self.timer = None
		self.owner = self.status = self.root_application = self.gutter = None
		self.editor.editor_session = None
		if not isinstance(self.editor, WritingText) and hasattr(self.editor, "command_font"):
			del self.editor.command_font


class BlockPlaceholder(tk.Frame):
	"""Caption or argument code above a body, within a white dashed partition.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	session : ComponentController
		Root, editable fragment or preview controller to update.
	span : Span
		Half-open source range of the component or field.
	block : Figure or CustomCommand
		Indexed block whose caption, arguments and body form the folded
		preview.
	"""

	def __init__(self, master: tk.Misc, session: ComponentController, span: Span, block: Figure | CustomCommand) -> None:
		super().__init__(master, borderwidth=0, relief="flat", highlightthickness=1, cursor="hand2")
		color_widget(self, background="folded_background", highlightbackground="folded_border", highlightcolor="folded_border")
		self.session, self.source_span = session, span
		self.editing_session = session.owner.editing_session if isinstance(session, ReadOnlyPreview) else session
		self.resize_pending = None
		self.target_width = component_content_width(master,self)
		self.preview_width = max(1, self.target_width-2)
		self.last_master_width = None
		self.last_x = None
		self.last_size = None
		self.configure(width=self.target_width)
		self.pack_propagate(False)
		self.content = tk.Frame(self, borderwidth=0)
		color_widget(self.content, background="folded_background")
		self.content.pack(fill="both", expand=True)
		command = "#" + block.name if span.kind == "custom_command" else "#figure"
		header=tk.Frame(self.content,borderwidth=0)
		color_widget(header,background="folded_background")
		header.pack(fill="x",padx=4,pady=(2,0));header.bind("<Button-1>",self.edit)
		self.indicator = tk.Label(header, text=command, font=session.document_tab.fonts["small"], borderwidth=0, padx=0, pady=0, cursor="hand2")
		color_widget(self.indicator, background="folded_background", foreground="folded_indicator")
		self.indicator.pack(side="left")
		self.indicator.bind("<Button-1>", self.edit)
		self.label_indicator=None
		if span.kind=='figure':
			self.label_indicator=tk.Label(header,text="",font=session.document_tab.fonts["small"],borderwidth=0,padx=0,pady=0,cursor="hand2")
			color_widget(self.label_indicator,background="folded_background",foreground="labels")
			self.update_label(block)
			self.label_indicator.bind("<Button-1>",self.edit)
		upper = tk.Frame(self.content, borderwidth=0)
		color_widget(upper, background="folded_background")
		upper.pack(fill="x")
		self.upper = ReadOnlyPreview(upper, self, literal=ContentLayout(block.arguments_value).text, code=True) if span.kind == "custom_command" else ReadOnlyPreview(upper, self, block.caption)
		self.divider = tk.Canvas(self.content, height=3, highlightthickness=0, borderwidth=0)
		color_widget(self.divider, background="folded_background")
		self.divider.pack(fill="x")
		self.divider.create_line(0, 1, 1, 1, fill=palette(self)["folded_border"], dash=(4, 3), tags="divider")
		self.divider.bind("<Configure>", self.draw_divider)
		self.divider.bind("<Button-1>", self.edit)
		lower = tk.Frame(self.content, borderwidth=0)
		color_widget(lower, background="folded_background")
		lower.pack(fill="x")
		from tyx.ui.components.body_preview import BlockBodyPreview
		self.lower = BlockBodyPreview(lower, self, block)
		self.preview_binding = self.lower.preview_binding
		self.preview_sessions = (self.upper, self.lower)
		self.bind("<Button-1>", self.edit)
		self.bind("<Configure>", self.configured, add=True)
		self.resize_binding = master.bind("<Configure>", self.master_configured, add=True)
		self.schedule_resize()

	@property
	def render_request(self) -> tyx.services.rendering.Request|None:
		return self.lower.render_request

	def update_label(self, block: Figure | CustomCommand) -> None:
		if self.label_indicator is None:return
		text=f"<{block.label.name}>" if block.label else ""
		if self.label_indicator.cget("text")==text:return
		self.label_indicator.configure(text=text)
		if text:self.label_indicator.pack(side="left",padx=(6,0))
		else:self.label_indicator.pack_forget()

	def refresh_preview(self, block: tyx.core.commands.CustomCommand|tyx.core.figures.Figure|None=None) -> None:
		if block is not None:self.update_label(block)
		self.lower.refresh(block, force=block is None)

	def configured(self, event: tk.Event) -> None:
		if event.x!=self.last_x:
			self.last_x=event.x
			self.schedule_resize()
		size = (event.width, event.height)
		if size != self.last_size:
			self.last_size = size
			self.session.invalidate_layout()

	def master_configured(self, event: tk.Event) -> None:
		if event.width != self.last_master_width:
			self.last_master_width = event.width
			self.schedule_resize()

	def draw_divider(self, event: tk.Event | None=None) -> None:
		self.divider.coords("divider", 0, 1, self.divider.winfo_width(), 1)

	def edit(self, event: tk.Event | None=None) -> str:
		self.session.open_component(self.source_span)
		return "break"

	def schedule_resize(self, event: tk.Event | None=None) -> None:
		if self.resize_pending is None:
			self.resize_pending = self.after_idle(self.fit_to_editor)

	def fit_to_editor(self) -> None:
		self.resize_pending = None
		width = component_content_width(self.master,self)
		if width != self.target_width:
			self.target_width = width
			self.preview_width = max(1, width-2)
			for preview in self.preview_sessions:
				preview.set_width(self.preview_width)
		self.lower.fit_height()
		height = stacked_requested_height(self.content)+2
		if int(self.cget("width")) != width or int(self.cget("height")) != height:
			self.configure(width=width, height=height)

	def destroy(self) -> None:
		if self.resize_pending is not None:
			self.after_cancel(self.resize_pending)
			self.resize_pending = None
		if self.master.winfo_exists():
			self.master.unbind("<Configure>", self.resize_binding)
		for preview in self.preview_sessions:
			preview.release()
		super().destroy()
