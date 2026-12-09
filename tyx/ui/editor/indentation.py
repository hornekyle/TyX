"""Indent selections as one source/native undo transaction.

Indent selections as one source/native undo transaction instead of
replacing them.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tkinter


from tyx.ui.editor.tabulation import tab_metrics, DEFAULT_TAB_WIDTH


def indented_edits(source: str,start: int,end: int,outdent: bool=False,tab_width: float=DEFAULT_TAB_WIDTH,space_width: float=0.5) -> tuple[list[tuple[int, int, str]], int, int]:
	"""Return the indented edits for the indentation.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	start : int
		Inclusive start of the affected range.
	end : int
		Exclusive end of the affected range.
	outdent : bool, optional
		Whether to enable outdent for this operation.
	tab_width : float, optional
		Tab width used by this operation.
	space_width : float, optional
		Space width used by this operation.

	Returns
	-------
	tuple[list[tuple[int, int, str]], int, int]
		The indented edits for the indentation.
	"""
	first=source.rfind('\n',0,start)+1
	last=end
	if end>start and source[end-1:end]=='\n':last=end-1
	starts=[first]+[i+1 for i in range(first,last) if source[i]=='\n']
	edits=[]
	for position in starts:
		if not outdent:edits.append((position,position,'\t'))
		else:
			count=0
			columns=0.0
			while columns+1e-9<tab_width and source[position+count:position+count+1] in (' ','\t'):
				char=source[position+count]
				columns = columns+space_width if char==' ' else tab_width
				count+=1
			if count:edits.append((position,position+count,''))
	return edits,first,last


def indent_widget(widget: tkinter.Text,outdent: bool=False) -> str:
	"""Return the indent widget for the indentation.

	Parameters
	----------
	widget : tkinter.Text
		Widget to configure, inspect or associate with the operation.
	outdent : bool, optional
		Whether to enable outdent for this operation.

	Returns
	-------
	str
		The indent widget for the indentation.
	"""
	from tyx.ui.editor.text import WritingText
	if str(widget.cget('state'))=='disabled':return 'break'
	selection=widget.tag_ranges('sel')
	if not selection and not outdent:
		widget.insert('insert','\t');return 'break'
	model=getattr(widget,'app',None)
	if model is not None and isinstance(widget, WritingText):
		if model.draft is not None:model.status.set('Apply or cancel the component first.');return 'break'
		source=model.document.text
		a,b=widget.selection() or (widget.source_offset('insert'),widget.source_offset('insert'))
	else:
		source=widget.get('1.0','end-1c')
		a=len(widget.get('1.0',selection[0] if selection else 'insert'))
		b=len(widget.get('1.0',selection[1] if selection else 'insert'))
	width,space = tab_metrics(widget)
	edits,first,last=indented_edits(source,a,b,outdent,width,space)
	if not edits:return 'break'
	end=source.find('\n',last)
	end=len(source) if end<0 else end
	change=sum(len(value)-(stop-start) for start,stop,value in edits)
	if model is not None and isinstance(widget, WritingText):
		model.document.replace_many(edits,a);model.changed(first)
		left,right=widget.widget_index(first),widget.widget_index(end+change)
	else:
		widget.edit_separator()
		autoseparators=widget.cget('autoseparators');widget.configure(autoseparators=False)
		try:
			for start,stop,value in sorted(edits,reverse=True):
				# Tcl character indexes account for non-BMP Unicode on older Tk builds.
				a=widget.tk.call('string','length',source[:start]);b=widget.tk.call('string','length',source[:stop])
				widget.replace(f'1.0+{a}c',f'1.0+{b}c',value)
		finally:widget.configure(autoseparators=autoseparators)
		widget.edit_separator()
		left='1.0+'+str(widget.tk.call('string','length',source[:first]))+'c'
		new_source=widget.get('1.0','end-1c')
		right='1.0+'+str(widget.tk.call('string','length',new_source[:end+change]))+'c'
	widget.tag_remove('sel','1.0','end');widget.tag_add('sel',left,right)
	widget.mark_set('insert',right);widget.see('insert')
	return 'break'
