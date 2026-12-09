"""Plain source tabs reuse the established text editing and projection engine."""
from __future__ import annotations
from tyx.ui.markdown.editor import MarkdownText
from tyx.ui.markdown.view import MarkdownView


class PlainText(MarkdownText):
	def style_source(self, *, refresh_navigation: bool=True) -> None:
		"""Display literal source using the configured raw-text font.

		Parameters
		----------
		refresh_navigation : bool, optional
			Whether deferred editing should refresh navigation.
		"""
		if self.style_timer is not None:self.after_cancel(self.style_timer);self.style_timer=None
		self.configure(font=self.app.document_tab.fonts['raw'])


class PlainView(MarkdownView):
	editor_type=PlainText
	supports_source_mode=False
