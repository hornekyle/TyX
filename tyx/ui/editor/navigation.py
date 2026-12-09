"""Word movement for ordinary Tk text drafts."""
from __future__ import annotations
import tkinter as tk
from tyx.core.word_navigation import word_offset


def move_text_word(text: tk.Text, direction: int, select: bool=False) -> None:
	"""Move or extend a selection by words without platform virtual key mappings.

	Parameters
	----------
	text : tkinter.Text
		Plain text draft, such as an equation or command argument field.
	direction : int
		Negative for left, positive for right.
	select : bool, optional
		Extend the selection from its existing anchor.
	"""
	source=text.get('1.0','end-1c');cursor=len(text.get('1.0','insert'))
	ranges=text.tag_ranges('sel')
	selection=tuple(len(text.get('1.0',index)) for index in ranges)
	anchor=(selection[1] if cursor==selection[0] else selection[0]) if selection else cursor
	offset=(selection[0] if direction<0 else selection[1]) if selection and not select else word_offset(source,cursor,direction)
	def index(position: int) -> str:
		"""Index the move text word.

		Parameters
		----------
		position : int
			Position at which the operation applies.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		length=int(text.tk.call('string','length',source[:position]))
		return f'1.0+{length}c'
	text.edit_separator()
	text.mark_set('insert',index(offset));text.tag_remove('sel','1.0','end')
	if select:text.tag_add('sel',index(min(anchor,offset)),index(max(anchor,offset)))
	text.see('insert')
