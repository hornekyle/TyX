"""Display-only Typst command styling shared by document and inline editors."""
from __future__ import annotations
from typing import Any, Callable, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tkinter import font as tkfont
	from tyx.core.source_types import Span
	import _tkinter
	import tkinter as tk


from tkinter import font

from tyx.core.syntax import Index
from tyx.ui.editor.colors import palette
from tyx.ui.editor.tabulation import tab_options


def configure_tag(widget: tk.Widget, tag: str, **options: Any) -> None:
	"""Avoid invalidating embedded windows when tag options are unchanged.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	tag : str
		Tk text tag whose configuration is updated.
	**options : dict, optional
		Tk text-tag options to update only when their values have changed.
	"""
	cache = getattr(widget, '_typst_tag_options', None)
	if cache is None:
		cache = widget._typst_tag_options = {}
	key = {name: str(value) for name, value in options.items()}
	if cache.get(tag) != key:
		widget.tag_configure(tag, **options)
		cache[tag] = key


def refresh_command_font(widget: tk.Widget) -> None:
	"""Use the configured monospace font while preserving bold command styling.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	"""
	session=getattr(widget,'app',None) or getattr(widget,'editor_session',None)
	tab=getattr(session,'document_tab',None) or getattr(widget._root(),'active_tab',None)
	base=tab.fonts['raw'] if tab is not None else 'TkFixedFont'
	if not hasattr(widget,'command_font'):widget.command_font=font.Font(root=widget,font=base)
	desired = base.actual() if isinstance(base, font.Font) else font.nametofont(base, root=widget).actual()
	desired['weight'] = 'bold'
	if widget.command_font.actual() != desired:
		widget.command_font.configure(**desired)


def highlight_commands(widget: tk.Widget, source: str, spans: Iterable[Span] | None=None, position: Callable[[int], _tkinter.Tcl_Obj]|Callable[[int], str]|None=None, *, code: bool=False) -> None:
	"""Tag commands in bold red, mapping source ranges through the writing view.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	source : str
		Unmodified Typst source to inspect or transform.
	spans : iterable of Span, optional
		Precomputed command ranges for the supplied source.
	position : callable, optional
		Convert a Python source offset to a Tk text index.
	code : bool, optional
		Treat the input as Typst code rather than markup. Defaults to
		``False``.
	"""
	refresh_command_font(widget)
	configure_tag(widget, "typst_command", foreground=palette(widget)["commands"], font=widget.command_font, **tab_options(widget,widget.command_font))
	if position is None:
		def position(offset: int) -> str:
			"""Return the position for the highlight commands.

			Parameters
			----------
			offset : int
				Python character offset in the source text.

			Returns
			-------
			str
				The position for the highlight commands.
			"""
			length = widget.tk.call("string", "length", source[:offset])
			return f"1.0+{length}c"
	widget.tag_remove("typst_command", "1.0", "end")
	index = Index(source, code=code) if spans is None else None
	for span in index.commands if spans is None else spans:
		widget.tag_add("typst_command", position(span.start), position(span.end))
	widget.tag_raise("typst_command")
	widget.tag_raise("sel")
	if index is not None: highlight_comments(widget, source, index, position, code=code)


def highlight_labels(widget: tk.Widget,source: str,index: Index | None=None,position: Callable[[int], _tkinter.Tcl_Obj]|Callable[[int], str]|None=None,*,code: bool=False,font: tkfont.Font | None=None) -> None:
	"""Color labels and all literal label references bold purple.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	source : str
		Unmodified Typst source to inspect or transform.
	index : Index, optional
		Syntax index for the corresponding, unmodified source.
	position : callable, optional
		Convert a Python source offset to a Tk text index.
	code : bool, optional
		Treat the input as Typst code rather than markup. Defaults to
		``False``.
	font : tkinter.font.Font, optional
		Font used for label/reference styling.
	"""
	index=index or Index(source,code=code)
	if position is None:
		position=lambda offset: f"1.0+{widget.tk.call('string','length',source[:offset])}c"
	if font is None:
		if not hasattr(widget,'command_font'): highlight_commands(widget,source,code=code)
		font=widget.command_font
	configure_tag(widget, 'typst_label',foreground=palette(widget)['labels'],font=font)
	widget.tag_remove('typst_label','1.0','end')
	for span in [*index.labels, *index.references]:
		if any(view.span.start <= span.start and span.end <= view.span.end for view in getattr(widget, "_views", {}).values()): continue
		widget.tag_add('typst_label',position(span.start),position(span.end))
	widget.tag_raise('typst_label');widget.tag_raise('sel')
	highlight_raw(widget,source,index,position,code=code)


def highlight_raw(widget: tk.Widget, source: str, index: Index | None=None, position: Callable | None=None, *, code: bool=False) -> None:
	"""Raw tokens override enclosing styling without changing literal source.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	source : str
		Unmodified Typst source to inspect or transform.
	index : Index, optional
		Syntax index for the corresponding, unmodified source.
	position : callable, optional
		Convert a Python source offset to a Tk text index.
	code : bool, optional
		Treat the input as Typst code rather than markup. Defaults to
		``False``.
	"""
	index = index or Index(source, code=code)
	if position is None:
		position = lambda offset: f"1.0+{widget.tk.call('string','length',source[:offset])}c"
	session = getattr(widget, 'app', None) or getattr(widget, 'editor_session', None)
	tab = getattr(session, 'document_tab', None) or getattr(widget._root(), 'active_tab', None)
	raw_font = tab.fonts['raw'] if tab is not None else 'TkFixedFont'
	for tag in ('raw_inline','raw_block'):
		configure_tag(widget, tag,foreground=palette(widget)[tag],font=raw_font,**tab_options(widget,raw_font))
		widget.tag_remove(tag,'1.0','end')
	for span in index.raw:
		if any(view.span.start <= span.start and span.end <= view.span.end for view in getattr(widget,'_views',{}).values()): continue
		widget.tag_add(span.kind,position(span.start),position(span.end))
	for tag in ('raw_inline','raw_block'): widget.tag_raise(tag)
	highlight_comments(widget, source, index, position, code=code)
	widget.tag_raise('sel')


def highlight_comments(widget: tk.Widget, source: str, index: Index | None=None, position: Callable[[int], _tkinter.Tcl_Obj|str]|None=None, *, code: bool=False) -> None:
	"""Apply regular monospace comment styling above enclosing command tags.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	source : str
		Unmodified Typst source to inspect or transform.
	index : Index, optional
		Syntax index for the corresponding, unmodified source.
	position : callable, optional
		Convert a Python source offset to a Tk text index.
	code : bool, optional
		Treat the input as Typst code rather than markup. Defaults to
		``False``.
	"""
	index = index or Index(source, code=code)
	if position is None:
		position = lambda offset: f"1.0+{widget.tk.call('string', 'length', source[:offset])}c"
	session = getattr(widget, 'app', None) or getattr(widget, 'editor_session', None)
	tab = getattr(session, 'document_tab', None) or getattr(widget._root(), 'active_tab', None)
	face = tab.fonts['raw'] if tab is not None else 'TkFixedFont'
	configure_tag(widget, 'comment', foreground=palette(widget)['comment'], font=face, **tab_options(widget, face))
	widget.tag_remove('comment', '1.0', 'end')
	for span in index.comments:
		if any(view.span.start <= span.start and span.end <= view.span.end for view in getattr(widget, '_views', {}).values()): continue
		widget.tag_add('comment', position(span.start), position(span.end))
	widget.tag_raise('comment')
	widget.tag_raise('sel')
