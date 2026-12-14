"""Per-view editing operations and the shared editor-host interface."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import Iterator, TYPE_CHECKING

from tyx.services.rendering import Request
from tyx.ui.dialogs.prompts import messagebox
from tyx.ui.editor.colors import palette
from tyx.ui.editor.contracts import EditorContext, ReadFlag
from tyx.ui.editor.scrolling import install_wheel_routing
from tyx.ui.editor.text import WritingText
from tyx.ui.preview.binding import PreviewBinding

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	from tyx.ui.app import Application
	from tyx.ui.components.equation import InlineEquation
	from tyx.ui.components.blocks import InlineBlock, InlineFigure, InlineCommand
	from tyx.ui.components.arguments import ArgumentField


class EditorController:
	"""Editing behavior owned by a view or staged fragment."""

	def __init__(self, context: EditorContext) -> None:
		"""Initialize the editor controller.

		Parameters
		----------
		context : EditorContext
			Source declarations or owning context available to the operation.
		"""
		self.context = context

	def other_view_draft(self) -> InlineEquation | InlineFigure | InlineCommand | None:
		"""Return the other view draft for the editor controller.

		Returns
		-------
		InlineEquation | InlineFigure | InlineCommand | None
			The other view draft for the editor controller.
		"""
		view=self.context.document_tab
		return next((item.draft for item in view.owner_doc.views if item is not view and item.draft is not None),None)

	def make_component(self, master: WritingText, span: Span) -> tk.Widget:
		"""Make component.

		Parameters
		----------
		master : WritingText
			Parent Tk widget in the same Tcl interpreter.
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		tk.Widget
			Value produced by the requested operation.
		"""
		from tyx.ui.components.blocks import InlineCommand, InlineFigure
		if span.kind == "equation":
			return self.context.prepare_component(self.context.make_equation(master, span), master)
		if self.context.editing_span == span:
			self.context.editing_span = None
			self.context.draft = (InlineCommand if span.kind == "custom_command" else InlineFigure)(master, self.context, span)
			self.context.draft.bind("<Configure>", lambda e: self.context.invalidate_layout(), add=True)
			return self.context.prepare_component(self.context.draft, master)
		from tyx.ui.components.folded import BlockPlaceholder
		figure = next(item for item in [*self.context.document.index.figures, *self.context.document.index.custom_commands] if item.span == span)
		return self.context.prepare_component(BlockPlaceholder(master, self.context, span, figure), master)

	def prepare_component(self, widget: tk.Widget, editor: WritingText) -> tk.Widget:
		"""Prepare the component.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		editor : WritingText
			Text editor that owns the source-to-display projection.

		Returns
		-------
		tk.Widget
			Value produced by the requested operation.
		"""
		widget.wheel_editor = editor
		install_wheel_routing(widget)
		from tyx.ui.editor.menu import component_menu
		component_menu(widget, editor)
		return widget

	def open_component(self, span: Span) -> None:
		"""Open the component.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		other=self.context.other_view_draft()
		if other is not None:
			self.context.status.set('Apply or cancel the inline edit in the other view first.');return
		if self.context.draft is not None:
			self.context.draft.focus_editor()
			return
		self.context.editing_span = span
		self.context.editor.project(span.start)
		if span.kind!='equation':self.context.queue_rendering()
		self.context.editor.see(self.context.editor.widget_index(span.start))
		if self.context.draft is not None:
			self.context.draft.focus_editor()
		self.context.invalidate_layout()

	def open_equation(self, span: Span) -> None:
		"""Open the equation.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		self.context.open_component(span)

	def cancel_equation(self) -> str:
		"""Cancel the equation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.context.draft is not None:
			cursor = self.context.draft.span.start
			self.context.draft = None
			self.context.root_application.last_session = self.context
			self.context.changed(cursor)
			self.context.editor.focus_set()
		return "break"

	def sessions(self) -> Iterator[ComponentController]:
		"""Return the sessions for the editor controller.

		Yields
		------
		ComponentController
			The sessions for the editor controller.
		"""
		from tyx.ui.components.blocks import InlineBlock
		yield self.context
		if isinstance(self.context.draft, InlineBlock):
			for child in self.context.draft.sessions:
				yield from child.sessions()

	def render_sessions(self) -> Iterator[ComponentController]:
		"""Include read-only folded projections in background equation rendering.

		Yields
		------
		ComponentController
			Live rendering controller, including recursive folded preview
			controllers.
		"""
		from tyx.ui.components.blocks import InlineBlock
		yield self.context
		for preview in self.context.preview_sources():
			yield from preview.render_sessions()
		if isinstance(self.context.draft, InlineBlock):
			for child in self.context.draft.sessions:
				yield from child.render_sessions()

	def focus_widget(self) -> tk.Text:
		"""Focus the widget.

		Returns
		-------
		tk.Text
			Value produced by the requested operation.
		"""
		return self.context.root_application.focus_get()

	def undo_local(self, redo: bool=False) -> str:
		"""Undo the local.

		Parameters
		----------
		redo : bool, optional
			Whether to enable redo for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		from tyx.ui.components.arguments import ArgumentField
		from tyx.ui.components.equation import InlineEquation
		if self.context.other_view_draft() is not None:
			self.context.status.set('Apply or cancel the inline edit in the other view first.');return 'break'
		if isinstance(self.context.draft, ArgumentField) and self.context.focus_widget() is self.context.draft.arguments_text:
			return self.context.draft.undo_arguments(redo)
		if isinstance(self.context.draft, InlineEquation):
			try:
				(self.context.draft.code.edit_redo if redo else self.context.draft.code.edit_undo)()
			except tk.TclError:
				pass
		elif self.context.draft is None:
			method = self.context.document.redo if redo else self.context.document.undo
			self.context.changed(method(self.context.editor.source_offset("insert")))
		else:
			self.context.status.set("Focus a component field to undo its edits, or apply/cancel the component first.")
		return "break"

	def insert_blank_figure(self) -> None:
		"""Insert the blank figure."""
		if self.context.document.syntax!='typst':return
		start = self.context.insert_text("#figure(caption: [])[]")
		if start is not None and not self.context.source_mode.get():
			span = next((s for s in self.context.document.index.components if s.start == start and s.kind == "figure"), None)
			if span:
				self.context.open_component(span)

	def navigate_source(self, offset: int, end: int | None=None) -> None:
		"""Unfold containing blocks to reveal a target in a nested content field.

		Parameters
		----------
		offset : int
			Python character offset in the original source.
		end : int, optional
			Exclusive Python character offset where the source range ends.
		"""
		if not self.context.source_mode.get():
			for span in self.context.document.index.components:
				if span.kind not in ("figure", "custom_command") or not span.start < offset < span.end:
					continue
				figure = next(item for item in [*self.context.document.index.figures, *self.context.document.index.custom_commands] if item.span == span)
				if span.kind == "custom_command" and figure.arguments.start <= offset < figure.arguments.end:
					self.context.open_component(span)
					self.context.draft.navigate_arguments(offset-figure.arguments.start, None if end is None else end-figure.arguments.start)
					return
				if span.kind=="figure" and (local := figure.argument_offset(offset)) is not None:
					self.context.open_component(span)
					local_end = None if end is None else figure.argument_offset(end-1)
					self.context.draft.navigate_arguments(local,None if local_end is None else local_end+1)
					return
				for field in (("body",) if span.kind == "custom_command" else ("caption", "body")):
					range_ = getattr(figure, field)
					if range_.start <= offset < range_.end:
						self.context.open_component(span)
						child = getattr(self.context.draft, field)
						layout = child.document.layout
						local = layout.display_offset(offset-range_.start) if layout else offset-range_.start
						local_end = None if end is None else (layout.display_offset(end-range_.start) if layout else end-range_.start)
						child.navigate_source(local, local_end)
						return
		self.context.editor.mark_set("insert", self.context.editor.widget_index(offset))
		self.context.editor.set_selection_anchor()
		self.context.editor.tag_remove("sel", "1.0", "end")
		if end is not None:
			self.context.editor.tag_add("sel", self.context.editor.widget_index(offset), self.context.editor.widget_index(end))
		self.context.editor.see("insert")
		self.context.root_application.last_session = self.context
		self.context.editor.focus_set()
		root = self.context.root_application
		root.queue_reveal(self.context.editor)

	def equation_request(self, span: Span, value: str | None=None) -> Request:
		"""Return the equation request for the editor controller.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		value : str | None, optional
			Value to validate, assign or convert.

		Returns
		-------
		Request
			The equation request for the editor controller.
		"""
		math = self.context.root_application.preferences.editor_fonts['math']
		source=self.context.document.text[span.start:span.end] if value is None else value
		display=len(source)>2 and source[1].isspace() and source[-2].isspace()
		return self.context.root_application.previews.intern_request(Request(source, self.context.document.context_before(span.start), self.context.root_path, self.context.document_tab.zoom, self.context.editor.winfo_fpixels("1i"), foreground=palette(self.context.editor)["equation_foreground"], background=palette(self.context.editor)["display_equation_background" if display else "equation_background"], math_family=math["family"], math_size=math["size"], math_weight=math["weight"], math_style="italic" if math["slant"] == "italic" else "normal", project_root=getattr(self.context.document_tab,'project_root','')))

	def make_equation(self, master: WritingText, span: Span) -> tk.Widget:
		"""Make equation.

		Parameters
		----------
		master : WritingText
			Parent Tk widget in the same Tcl interpreter.
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		tk.Widget
			Value produced by the requested operation.
		"""
		from tyx.ui.components.equation import InlineEquation
		if self.context.editing_span == span:
			self.context.editing_span = None
			self.context.draft = InlineEquation(master, self.context, span)
			self.context.draft.bind("<Configure>", lambda e: self.context.invalidate_layout(), add=True)
			return self.context.draft
		frame = ttk.Frame(master)
		frame.source_span = span
		label = ttk.Label(frame, text="Rendering equation…", cursor="hand2")
		label.pack()
		value=self.context.document.text[span.start:span.end]
		if len(value)>2 and value[1].isspace() and value[-2].isspace():
			from tyx.ui.components.layout import fit_display_equation
			fit_display_equation(master,frame,label)
		else:
			from tyx.ui.editor.colors import color_equation_box
			color_equation_box(frame,label,False)
		label.bind("<Button-1>", lambda e: self.context.open_equation(frame.source_span))
		request = self.context.equation_request(span)
		frame.render_request = request
		frame.preview_binding = PreviewBinding(label, request.key, False, request = request)
		return frame

	def finish_draft(self, *, confirm: bool=True) -> bool:
		"""Finish component edits, optionally asking whether to keep them.

		Parameters
		----------
		confirm : bool, optional
			Ask before applying or discarding edits; saves apply them directly.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		if self.context.draft is None:
			return True
		answer = True if not confirm else messagebox.askyesnocancel("Component edit", "Apply this component and its nested edits before continuing?\nChoose No to discard it and its nested edits.", parent=self.context.root_application)
		if answer is None:
			return False
		if answer:
			self.context.draft.apply(require_preview=confirm)
			return self.context.draft is None
		self.context.cancel_equation()
		return True

	def toggle_source(self) -> None:
		"""Toggle the source."""
		if self.context.draft is not None:
			self.context.source_mode.set(False)
			self.context.status.set("Apply or cancel the component edit before switching views.")
			return
		cursor = self.context.editor.source_offset("insert")
		# Source mode belongs to this view. No source/index/tree or sibling-view
		# changes are needed, including inside recursive caption/body editors.
		self.context.editor.project(cursor)
		self.context.invalidate_layout()
		self.context.queue_rendering()
		self.context.root_application.update_reference_access()
		self.context.editor.focus_set()

	def insert_text(self, value: str) -> int | None:
		"""Insert the text.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		int | None
			Result of the operation, or None when no value is available.
		"""
		if self.context.document.read_only:return None
		if not self.context.finish_draft():
			return None
		cursor = self.context.editor.source_offset("insert")
		start, end = self.context.editor.selection() or (cursor, cursor)
		self.context.document.replace(start, end, value, cursor)
		self.context.changed(start + len(value))
		self.context.editor.focus_set()
		return start

	def insert_equation(self, display: bool=True) -> str:
		"""Insert the equation.

		Parameters
		----------
		display : bool, optional
			Whether to enable display for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.context.document.read_only or self.context.document.syntax!='typst':return 'break'
		value = "$$"
		start = self.context.insert_text(value)
		if start is not None and not self.context.source_mode.get():
			span = next((s for s in self.context.document.index.components if s.start == start and s.kind == "equation"), None)
			if span:
				self.context.open_equation(span)
				if self.context.draft is not None:
					self.context.draft.display_equation=display
					self.context.draft.schedule_layout()
					self.context.draft.code.mark_set("insert","1.1")
		elif start is not None:
			self.context.editor.mark_set("insert",self.context.editor.widget_index(start+1))
		return "break"


class EditorHost:
	"""Delegate view operations to an explicitly owned editing controller."""
	editing: EditorController

	def preview_sources(self) -> Iterator[EditorHost]:
		"""Preview the sources.

		Yields
		------
		EditorHost
			Successive values produced by this traversal or managed operation.
		"""
		if isinstance(self.editor, WritingText): yield from self.editor.preview_sources()

	def refresh_gutter_font(self) -> None:
		"""Refresh the gutter font."""
		self.gutter.number_font.configure(**self.document_tab.fonts["text"].actual())

	def layout_pending(self) -> bool:
		"""Layout the pending.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return getattr(self.gutter, "pending", None) is not None

	def invalidate_layout(self) -> None:
		"""Invalidate the layout."""
		self.gutter.schedule()

	def other_view_draft(self) -> InlineEquation | InlineFigure | InlineCommand | None:
		"""Return the other view draft for the editor host.

		Returns
		-------
		InlineEquation | InlineFigure | InlineCommand | None
			The other view draft for the editor host.
		"""
		return self.editing.other_view_draft()

	def make_component(self, master: WritingText, span: Span) -> tk.Widget:
		"""Make component.

		Parameters
		----------
		master : WritingText
			Parent Tk widget in the same Tcl interpreter.
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		tk.Widget
			Value produced by the requested operation.
		"""
		return self.editing.make_component(master, span)

	def prepare_component(self, widget: tk.Widget, editor: WritingText) -> tk.Widget:
		"""Prepare the component.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		editor : WritingText
			Text editor that owns the source-to-display projection.

		Returns
		-------
		tk.Widget
			Value produced by the requested operation.
		"""
		return self.editing.prepare_component(widget, editor)

	def open_component(self, span: Span) -> None:
		"""Open the component.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		return self.editing.open_component(span)

	def open_equation(self, span: Span) -> None:
		"""Open the equation.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		return self.editing.open_equation(span)

	def cancel_equation(self) -> str:
		"""Cancel the equation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.editing.cancel_equation()

	def sessions(self) -> Iterator[ComponentController]:
		"""Return the sessions for the editor host.

		Returns
		-------
		Iterator[ComponentController]
			The sessions for the editor host.
		"""
		return self.editing.sessions()

	def render_sessions(self) -> Iterator[ComponentController]:
		"""Render the sessions.

		Returns
		-------
		Iterator[ComponentController]
			Iterator over the requested values.
		"""
		return self.editing.render_sessions()

	def focus_widget(self) -> tk.Text:
		"""Focus the widget.

		Returns
		-------
		tk.Text
			Value produced by the requested operation.
		"""
		return self.editing.focus_widget()

	def undo_local(self, redo: bool=False) -> str:
		"""Undo the local.

		Parameters
		----------
		redo : bool, optional
			Whether to enable redo for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.editing.undo_local(redo)

	def insert_blank_figure(self) -> None:
		"""Insert the blank figure."""
		return self.editing.insert_blank_figure()

	def navigate_source(self, offset: int, end: int | None=None) -> None:
		"""Navigate the source.

		Parameters
		----------
		offset : int
			Python character offset in the source text.
		end : int | None, optional
			Exclusive end of the affected range.
		"""
		return self.editing.navigate_source(offset, end)

	def equation_request(self, span: Span, value: str | None=None) -> Request:
		"""Return the equation request for the editor host.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		value : str | None, optional
			Value to validate, assign or convert.

		Returns
		-------
		Request
			The equation request for the editor host.
		"""
		return self.editing.equation_request(span, value)

	def make_equation(self, master: WritingText, span: Span) -> tk.Widget:
		"""Make equation.

		Parameters
		----------
		master : WritingText
			Parent Tk widget in the same Tcl interpreter.
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		tk.Widget
			Value produced by the requested operation.
		"""
		return self.editing.make_equation(master, span)

	def finish_draft(self, *, confirm: bool=True) -> bool:
		"""Finish component edits, optionally asking whether to keep them.

		Parameters
		----------
		confirm : bool, optional
			Ask before applying or discarding edits; saves apply them directly.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.editing.finish_draft(confirm=confirm)

	def toggle_source(self) -> None:
		"""Toggle the source."""
		return self.editing.toggle_source()

	def insert_text(self, value: str) -> int | None:
		"""Insert the text.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		int | None
			Result of the operation, or None when no value is available.
		"""
		return self.editing.insert_text(value)

	def insert_equation(self, display: bool=True) -> str:
		"""Insert the equation.

		Parameters
		----------
		display : bool, optional
			Whether to enable display for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.editing.insert_equation(display)


ComponentController = EditorHost


# Preserve the original contract and host imports while definitions stay focused.
__all__=['EditorController','EditorHost','ComponentController','EditorContext','ReadFlag']
