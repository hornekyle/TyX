"""Selection replacement and configurable surrounding for editable fields."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk


Editor = tk.Text | tk.Entry | ttk.Entry


def _editable(widget: Editor) -> bool:
	"""Return the editable for the selection editing.

	Parameters
	----------
	widget : Editor
		Widget to configure, inspect or associate with the operation.

	Returns
	-------
	bool
		The editable for the selection editing.
	"""
	return str(widget.cget('state'))=='normal' and not getattr(getattr(widget,'editor_session',None),'spell_readonly',False)


def paste_selection(widget: Editor) -> str:
	"""Paste clipboard text in place of the selection, independent of Tk platform.

	Parameters
	----------
	widget : tkinter.Text or tkinter.Entry or tkinter.ttk.Entry
		Editable document, staged field or ordinary text entry.

	Returns
	-------
	str
		Tk break result, including when the clipboard is unavailable.
	"""
	if not _editable(widget):return 'break'
	if hasattr(widget,'paste'):return widget.paste()
	try:value=widget.clipboard_get()
	except tk.TclError:return 'break'
	if isinstance(widget,tk.Text):
		ranges=widget.tag_ranges('sel');first,last=ranges if ranges else ('insert','insert')
		widget.edit_separator();widget.replace(first,last,value);widget.edit_separator();widget.see('insert')
	else:
		if widget.selection_present():widget.delete('sel.first','sel.last')
		widget.insert('insert',value)
	return 'break'


def surround_selection(widget: Editor, character: str, pairs: tuple[str,...]) -> bool:
	"""Surround selected source when an enabled opening character is typed.

	Parameters
	----------
	widget : tkinter.Text or tkinter.Entry or tkinter.ttk.Entry
		Editable field. Projected editors preserve hidden component source.
	character : str
		Typed character.
	pairs : tuple of str
		Configured opening/closing pairs.

	Returns
	-------
	bool
		Whether the key was handled. Original selected content remains selected.
	"""
	pair=next((pair for pair in pairs if pair[0]==character),None)
	if pair is None or not _editable(widget):return False
	if isinstance(widget,tk.Text):
		ranges=widget.tag_ranges('sel')
		if not ranges:return False
		if hasattr(widget,'source_offset'):
			context=widget.editor_session
			if context.draft is not None or context.other_view_draft() is not None:return True
			start,end=widget.selection();selected=context.document.text[start:end]
			context.document_break_group();context.document.replace(start,end,pair[0]+selected+pair[1],widget.source_offset('insert'))
			context.changed(end+2)
			first,last=widget.widget_index(start+1),widget.widget_index(end+1)
		else:
			first,last=map(str,ranges);selected=widget.get(first,last)
			widget.edit_separator();widget.replace(first,last,pair[0]+selected+pair[1]);widget.edit_separator()
			length=int(widget.tk.call('string','length',selected));first=widget.index(first+'+1c');last=widget.index(first+f'+{length}c')
		widget.tag_remove('sel','1.0','end');widget.tag_add('sel',first,last);widget.mark_set('insert',last)
		widget.mark_set(widget.tk.call('::tk::TextAnchor',str(widget)),first);widget.see('insert')
	else:
		if not widget.selection_present():return False
		start,end=widget.index('sel.first'),widget.index('sel.last')
		selected=str(widget.tk.call('string','range',widget.get(),start,end-1))
		widget.delete(start,end);widget.insert(start,pair[0]+selected+pair[1])
		widget.selection_range(start+1,end+1);widget.icursor(end+1)
	return True
