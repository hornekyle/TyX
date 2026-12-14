"""Capabilities shared by pane and fragment editing controllers."""
from __future__ import annotations
from typing import Iterable, Iterator, Mapping, Protocol, Sequence, TYPE_CHECKING
from tyx.ui.preview.contracts import PreviewView

if TYPE_CHECKING:
	import tkinter as tk
	from tkinter import font
	from tyx.core.document import Document
	from tyx.core.source_types import Span
	from tyx.services.rendering import Request
	from tyx.ui.app import Application
	from tyx.ui.components.equation import InlineEquation
	from tyx.ui.components.blocks import InlineBlock, InlineFigure, InlineCommand
	from tyx.ui.editor.editing import EditorHost
	from tyx.ui.editor.text import WritingText
	from tyx.ui.preview.binding import PreviewBinding


class DraftPeer(Protocol):
	"""Expose draft presence for protection across sibling panes."""
	@property
	def draft(self) -> InlineEquation | InlineBlock | None:
		"""Return the draft for the draft peer.

		Returns
		-------
		InlineEquation | InlineBlock | None
			The draft for the draft peer.
		"""
		...


class DraftGroup(Protocol):
	"""Supply sibling drafts without exposing document-view construction."""
	@property
	def views(self) -> Sequence[DraftPeer]:
		"""Return the views for the draft group.

		Returns
		-------
		Sequence[DraftPeer]
			The views for the draft group.
		"""
		...


class EditorView(PreviewView, Protocol):
	"""Supply editing presentation and sibling-draft protection."""
	@property
	def fonts(self) -> Mapping[str, font.Font]:
		"""Return the fonts for the editor view.

		Returns
		-------
		Mapping[str, font.Font]
			The fonts for the editor view.
		"""
		...

	@property
	def root_path(self) -> str:
		"""Return the root path for the editor view.

		Returns
		-------
		str
			The root path for the editor view.
		"""
		...

	@property
	def project_root(self) -> str:
		"""Project the root.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		...

	@property
	def owner_doc(self) -> DraftGroup:
		"""Return the owner doc for the editor view.

		Returns
		-------
		DraftGroup
			The owner doc for the editor view.
		"""
		...


class ReadFlag(Protocol):
	def get(self) -> bool:
		"""Get the read flag.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		...
	def set(self, value: bool) -> None:
		"""Set the read flag.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		...


class EditorContext(Protocol):
	preview_bindings: list[PreviewBinding]
	document: Document
	document_tab: EditorView
	root_application: Application
	editor: WritingText
	status: tk.StringVar
	draft: InlineEquation | InlineBlock | None
	editing_span: Span | None
	source_mode: ReadFlag

	@property
	def root_path(self) -> str:
		"""Return the root path for the editor context.

		Returns
		-------
		str
			The root path for the editor context.
		"""
		...

	def changed(self, cursor: int = 0) -> None:
		"""Propagate editor context changes to dependent state and views.

		Parameters
		----------
		cursor : int, optional
			Parser position or token cursor used to read source.
		"""
		...
	def queue_rendering(self, extra: Iterable[Request] = ()) -> None:
		"""Queue the rendering.

		Parameters
		----------
		extra : Iterable[Request], optional
			Extra used by this operation.
		"""
		...
	def document_break_group(self) -> None:
		"""Finish the current undo coalescing group."""
		...
	def invalidate_layout(self) -> None:
		"""Invalidate the layout."""
		...
	def layout_pending(self) -> bool:
		"""Layout the pending.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		...
	def refresh_gutter_font(self) -> None:
		"""Refresh the gutter font."""
		...
	def preview_sources(self) -> Iterator[EditorHost]:
		"""Preview the sources.

		Returns
		-------
		Iterator[EditorHost]
			Iterator over the requested values.
		"""
		...
	def other_view_draft(self) -> InlineEquation | InlineFigure | InlineCommand | None:
		"""Return the other view draft for the editor context.

		Returns
		-------
		InlineEquation | InlineFigure | InlineCommand | None
			The other view draft for the editor context.
		"""
		...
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
		...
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
		...
	def open_component(self, span: Span) -> None:
		"""Open the component.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		...
	def open_equation(self, span: Span) -> None:
		"""Open the equation.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		...
	def cancel_equation(self) -> str:
		"""Cancel the equation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		...
	def sessions(self) -> Iterator[EditorHost]:
		"""Return the sessions for the editor context.

		Returns
		-------
		Iterator[EditorHost]
			The sessions for the editor context.
		"""
		...
	def render_sessions(self) -> Iterator[EditorHost]:
		"""Render the sessions.

		Returns
		-------
		Iterator[EditorHost]
			Iterator over the requested values.
		"""
		...
	def focus_widget(self) -> tk.Text:
		"""Focus the widget.

		Returns
		-------
		tk.Text
			Value produced by the requested operation.
		"""
		...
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
		...
	def insert_blank_figure(self) -> None:
		"""Insert the blank figure."""
		...
	def navigate_source(self, offset: int, end: int | None=None) -> None:
		"""Navigate the source.

		Parameters
		----------
		offset : int
			Python character offset in the source text.
		end : int | None, optional
			Exclusive end of the affected range.
		"""
		...
	def equation_request(self, span: Span, value: str | None=None) -> Request:
		"""Return the equation request for the editor context.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		value : str | None, optional
			Value to validate, assign or convert.

		Returns
		-------
		Request
			The equation request for the editor context.
		"""
		...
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
		...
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
		...
	def toggle_source(self) -> None:
		"""Toggle the source."""
		...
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
		...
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
		...


