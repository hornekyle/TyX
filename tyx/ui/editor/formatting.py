"""Debounced document decorations, separate from immediate source projection."""
from __future__ import annotations
from typing import TYPE_CHECKING
from tyx.ui.editor.colors import palette
from tyx.ui.editor.highlighting import configure_tag, highlight_commands, highlight_labels
from tyx.ui.editor.tabulation import tab_options
from tyx.ui.editor.emphasis import highlight_emphasis

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText

FORMATTING_DELAY_MS=350


class DocumentFormatting:
	"""Apply decorations once after typing pauses, using the latest document.

	Parameters
	----------
	editor : WritingText
		Immediately updated source projection receiving display-only tags.
	"""
	def __init__(self, editor: WritingText) -> None:
		"""Initialize the document formatting.

		Parameters
		----------
		editor : WritingText
			Text editor that owns the source-to-display projection.
		"""
		self.editor=editor;self.timer: str | None=None;self.closed=False

	def request(self, *, immediate: bool=False) -> None:
		"""Restart the quiet period, or format an explicit view/load immediately.

		Parameters
		----------
		immediate : bool, optional
			Apply now for initial loading or an explicit view-setting change.
		"""
		if self.closed:return
		if self.timer is not None:self.editor.after_cancel(self.timer);self.timer=None
		if immediate:self.apply()
		else:self.timer=self.editor.after(FORMATTING_DELAY_MS,self.apply)

	def apply(self) -> None:
		"""Style the current projection without replacing text or moving selection."""
		if self.timer is not None:self.editor.after_cancel(self.timer);self.timer=None
		editor=self.editor
		if self.closed or editor._document is not editor.app.document:return
		document=editor.app.document
		if editor._source is not document.text:return
		index=document.index
		configure_tag(editor,'heading',font=editor.app.document_tab.fonts['heading'],foreground=palette(editor)['headings'],**tab_options(editor,editor.app.document_tab.fonts['heading']))
		editor.tag_remove('heading','1.0','end')
		for span in index.headings:editor.tag_add('heading',editor.widget_index(span.start),editor.widget_index(span.end))
		editor.decorate_lists()
		highlight_commands(editor,document.text,index.commands,editor.widget_index)
		highlight_labels(editor,document.text,index,editor.widget_index,font=editor.app.document_tab.fonts['strong'])
		highlight_emphasis(editor)
		editor.event_generate('<<FormattingChanged>>',when='tail')

	def close(self) -> None:
		"""Cancel pending decorations before the editor releases its Tcl command."""
		self.closed=True
		if self.timer is not None:self.editor.after_cancel(self.timer);self.timer=None
