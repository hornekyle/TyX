"""One-row, horizontally scrollable slots for type-specific pane controls."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from tyx.ui.icons import IconButton
from tyx.ui.toolbar import Tooltip
from tyx.ui.themes.surfaces import register_surface
from tyx.settings.color_sequence import SEQUENCE, color_variants


class ViewControlSlot(ttk.Frame):
	"""Keep type controls accessible without moving shared pane actions.

	Parameters
	----------
	parent : tkinter.ttk.Frame
		Shared pane header containing the split, swap and close buttons.
	"""
	def __init__(self, parent: ttk.Frame) -> None:
		"""Initialize the view control slot.

		Parameters
		----------
		parent : ttk.Frame
			Parent widget or controller that owns the created resource.
		"""
		super().__init__(parent)
		self.pending: str | None=None;self.closed=False
		self.canvas=tk.Canvas(self,width=1,height=1,highlightthickness=0)
		register_surface(self.canvas,'panel')
		self.content=ttk.Frame(self.canvas)
		self.window=self.canvas.create_window(0,0,window=self.content,anchor='nw')
		self.back=IconButton(self,text='',icon_action='back',padding=1,command=lambda:self.canvas.xview_scroll(-1,'units'))
		self.forward=IconButton(self,text='',icon_action='forward',padding=1,command=lambda:self.canvas.xview_scroll(1,'units'))
		Tooltip(self.back,'Scroll view controls left');Tooltip(self.forward,'Scroll view controls right')
		self.canvas.configure(xscrollincrement=40)
		self.canvas.bind('<Configure>',self.schedule);self.content.bind('<Configure>',self.schedule)
		self.bind('<Configure>',self.schedule)
		self.canvas.bind('<Shift-MouseWheel>',self.wheel)

	def schedule(self, event: tk.Event | None=None) -> None:
		"""Schedule deferred view control slot work without duplicating its timer.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if not self.closed and self.pending is None:self.pending=self.after_idle(self.refresh)

	def refresh(self) -> None:
		"""Refresh the view control slot from its current state."""
		if self.pending is not None:self.after_cancel(self.pending)
		self.pending=None
		if self.closed:return
		needed=self.content.winfo_reqwidth();total=max(1,self.winfo_width())
		height=self.content.winfo_reqheight();left=right=0
		if needed>total:
			left=self.back.winfo_reqwidth();right=self.forward.winfo_reqwidth()
			height=max(height,self.back.winfo_reqheight(),self.forward.winfo_reqheight())
			self.back.place(x=0,y=0,width=left,height=height)
			self.forward.place(x=max(0,total-right),y=0,width=right,height=height)
		else:
			self.back.place_forget();self.forward.place_forget();self.canvas.xview_moveto(0)
		available=max(1,total-left-right);width=max(needed,available)
		self.configure(height=height)
		self.canvas.place(x=left,y=0,width=available,height=height)
		self.canvas.configure(scrollregion=(0,0,width,height))
		self.canvas.itemconfigure(self.window,width=width,height=height)

	def wheel(self, event: tk.Event) -> str:
		"""Return the wheel for the view control slot.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The wheel for the view control slot.
		"""
		self.canvas.xview_scroll(-1 if event.delta>0 else 1,'units');return 'break'

	def destroy(self) -> None:
		"""Destroy the view control slot and release its resources."""
		self.closed=True
		if self.pending is not None:self.after_cancel(self.pending);self.pending=None
		super().destroy()



def tinted_style(style: ttk.Style, base: str, color: str) -> str:
	"""Define a pane accent style only when its color is not prepared.

	Parameters
	----------
	style : tkinter.ttk.Style
		Active theme registry.
	base : str
		Existing widget style to inherit.
	color : str
		Light document identity color.

	Returns
	-------
	str
		Derived style name.
	"""
	name=f'View{color[1:]}.{base}'
	if style.lookup(name,'background')!=color:
		style.configure(name,background=color)
		style.map(name,background=[('disabled',color),('!disabled',color)],foreground=[('!disabled','#202020')])
	return name


def initialize_toolbar_styles(master: tk.Misc) -> None:
	"""Prepare palette accents before panes exist, avoiding open-time broadcasts.

	Parameters
	----------
	master : tkinter.Misc
		Application interpreter owning the theme registry.
	"""
	style=ttk.Style(master)
	for accent in SEQUENCE:
		for base in ('TFrame','TLabel','TCheckbutton','TButton'):tinted_style(style,base,color_variants(accent)[1])

def tint_toolbar(header: ttk.Frame, color: str | None) -> None:
	"""Tint one active pane header while preserving inactive theme styles.

	Parameters
	----------
	header : tkinter.ttk.Frame
		Header containing type controls and shared pane actions.
	color : str or None
		Light identity color, or None to restore the theme appearance.
	"""
	style=ttk.Style(header);key=(style.theme_use(),color)
	if getattr(header,'_toolbar_tint',None)==key:return
	header._toolbar_tint=key
	pending: list[tk.Widget]=[header]
	while pending:
		widget=pending.pop();pending.extend(widget.winfo_children())
		if isinstance(widget,tk.Canvas):
			widget.theme_surface_background=color
			widget.configure(background=color or style.lookup('TFrame','background') or '#d9d9d9')
		elif widget.winfo_class() in ('TFrame','TLabel','TCheckbutton','TButton'):
			original=getattr(widget,'_toolbar_original_style',None)
			if original is None:
				original=str(widget.cget('style'));widget._toolbar_original_style=original
			if color is None:
				widget.configure(style=original);continue
			name=tinted_style(style,original or widget.winfo_class(),color)
			widget.configure(style=name)
