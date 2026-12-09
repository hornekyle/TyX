"""Compose markup font styles while retaining heading and definition fonts."""
from __future__ import annotations
from typing import Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.syntax import Index
	import tyx.ui.editor.text


from tyx.core.formatting import styled_runs
from tyx.ui.editor.highlighting import configure_tag
from tyx.ui.editor.tabulation import tab_options




def highlight_emphasis(widget: tyx.ui.editor.text.WritingText) -> None:
	"""Style existing text without modifying source or recreating components.

	Parameters
	----------
	widget : WritingText
		Widget whose appearance, geometry or bindings are updated.
	"""
	for tag in widget.tag_names():
		if str(tag).startswith('markup_'):widget.tag_remove(tag,'1.0','end')
	for start,end,tag in styled_runs(widget.app.document.index):
		face=widget.app.document_tab.fonts[tag]
		configure_tag(widget,tag,font=face,**tab_options(widget,face))
		widget.tag_add(tag,widget.widget_index(start),widget.widget_index(end));widget.tag_raise(tag)
	for tag in ('typst_command','typst_label','raw_inline','raw_block','comment','sel'):
		if tag in widget.tag_names():widget.tag_raise(tag)
