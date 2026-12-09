"""Themed modal prompts and color selection with icons on every action button."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING


import colorsys
import tkinter as tk
from tkinter import ttk
from collections.abc import Sequence
from types import SimpleNamespace
from tyx.ui.icons import IconButton
from tyx.settings.color_sequence import PALETTE_VARIANTS


class ModalDialog(tk.Toplevel):
	shortcut_context='prompt'

	def __init__(self, parent: tk.Misc, title: str) -> None:
		super().__init__(parent)
		from tyx.ui.themes.surfaces import register_surface
		register_surface(self)
		self.withdraw();self.title(title);self.transient(parent.winfo_toplevel())
		self.previous_grab = self.grab_current(); self.previous_focus = parent.focus_get()
		self.initial_focus: tk.Widget | None = None
		self.content = ttk.Frame(self,padding=12); self.content.pack(fill='both',expand=True)
		self.actions = ttk.Frame(self,padding=(12,0,12,10)); self.actions.pack(fill='x')
		self.protocol('WM_DELETE_WINDOW',self.cancel)
		self.bind('<Escape>',lambda e:self.cancel())
		self.bind('<Return>',lambda e:self.accept())

	def show(self) -> None:
		self.update_idletasks()
		parent=self.master.winfo_toplevel()
		x=parent.winfo_rootx()+max(0,(parent.winfo_width()-self.winfo_reqwidth())//2)
		y=parent.winfo_rooty()+max(0,(parent.winfo_height()-self.winfo_reqheight())//2)
		self.geometry(f'+{max(0,x)}+{max(0,y)}');self.deiconify();self.lift()
		self.grab_set()
		if self.initial_focus is not None:self.initial_focus.focus_set()
		self.wait_window()

	def finish(self) -> None:
		self.destroy()

	def cancel(self) -> None:self.destroy()

	def destroy(self) -> None:
		super().destroy()
		# Release Tcl variables on the GUI thread rather than in later cyclic GC.
		if hasattr(self,'value'):self.value = None
		if hasattr(self,'channels'):self.channels.clear()
		if self.previous_grab is not None and self.previous_grab.winfo_exists():self.previous_grab.grab_set()
		if self.previous_focus is not None and self.previous_focus.winfo_exists():self.previous_focus.focus_set()


class MessageDialog(ModalDialog):
	def __init__(self, parent: tk.Misc, title: str, message: str, choices: Sequence[tuple[str, str]], default: str | None = None, cancel_value: str | None = None) -> None:
		super().__init__(parent,title)
		self.result: str | None = cancel_value
		ttk.Label(self.content,text=message,wraplength=480,justify='left').pack(fill='both',expand=True)
		self.buttons = []; self.default_value = choices[0][1]
		for label,value in choices:
			button=IconButton(self.actions,text=label,command=lambda result=value:self.choose(result))
			button.pack(side='left',padx=3);self.buttons.append(button)
			if self.initial_focus is None or label.lower()==default:
				self.initial_focus = button; self.default_value=value

	def accept(self) -> None:
		focused=self.focus_get()
		if focused in self.buttons:focused.invoke()
		else:self.choose(self.default_value)

	def choose(self, value: str) -> None:
		self.result = value
		self.finish()


class StringDialog(ModalDialog):
	def __init__(self, parent: tk.Misc, title: str, prompt: str, initialvalue: str = '', show: str | None = None) -> None:
		super().__init__(parent,title)
		self.result: str | None = None
		ttk.Label(self.content,text=prompt,wraplength=480,justify='left').pack(anchor='w')
		self.value = tk.StringVar(self,value=initialvalue)
		self.entry = ttk.Entry(self.content,textvariable=self.value,width=48,show=show or '')
		self.entry.pack(fill='x',pady=(8,0));self.entry.selection_range(0,'end');self.initial_focus = self.entry
		IconButton(self.actions,text='OK',command=self.accept).pack(side='left',padx=3)
		IconButton(self.actions,text='Cancel',command=self.cancel).pack(side='left',padx=3)

	def accept(self) -> None:self.result = self.value.get(); self.finish()


class ColorDialog(ModalDialog):
	def __init__(self, parent: tk.Misc, title: str, color: str | None) -> None:
		super().__init__(parent,title)
		self.result: tuple[tuple[int, int, int] | None, str | None] = (None, None)
		self.updating = False; self.swatches = []
		self.value = tk.StringVar(self,value=color or '#000000')
		self.channels = [tk.DoubleVar(self,value=0) for _ in range(3)]
		palette=ttk.Frame(self.content);palette.pack(fill='x')
		self.palette_buttons: dict[tuple[str,str],IconButton] = {}
		versions=('Standard','Light','Dark')
		for column,label in enumerate(versions,1):
			ttk.Label(palette,text=label,anchor='center').grid(row=0,column=column,sticky='ew')
			palette.columnconfigure(column,weight=1)
		for row,(name,colors) in enumerate(PALETTE_VARIANTS.items(),1):
			ttk.Label(palette,text=name).grid(row=row,column=0,sticky='w',padx=(0,8))
			for column,(version,value) in enumerate(zip(versions,colors),1):
				image=tk.PhotoImage(master=self,width=54,height=18)
				image.put('#000000',to=(0,0,54,18));image.put(value,to=(1,1,53,17));self.swatches.append(image)
				button=IconButton(palette,text='',image=image,command=lambda color=value:self.value.set(color))
				button.grid(row=row,column=column,sticky='ew',padx=2,pady=1)
				self.palette_buttons[name,version]=button
		row=ttk.Frame(self.content);row.pack(fill='x',pady=8)
		ttk.Label(row,text='Color (#rrggbb):').pack(side='left')
		self.entry = ttk.Entry(row,textvariable=self.value,width=14); self.entry.pack(side='left',padx=6)
		self.sample = tk.Label(row,text='Preview',width=12,highlightbackground='#000000',highlightcolor='#000000',highlightthickness=1,borderwidth=0); self.sample.pack(side='right')
		self.channel_labels: list[ttk.Label] = []
		self.slides: list[ttk.Scale] = []
		for i,(label,limit) in enumerate((('Hue',360),('Saturation',100),('Value',100))):
			row=ttk.Frame(self.content);row.pack(fill='x')
			ttk.Label(row,text=label,width=10).pack(side='left')
			slider=ttk.Scale(row,from_=0,to=limit,variable=self.channels[i],command=self.sliders)
			slider.pack(side='left',fill='x',expand=True);self.slides.append(slider)
			readout=ttk.Label(row,width=5,anchor='e');readout.pack(side='right');self.channel_labels.append(readout)
		self.error = ttk.Label(self.content,foreground='#c00000'); self.error.pack(anchor='w',pady=4)
		IconButton(self.actions,text='OK',command=self.accept).pack(side='left',padx=3)
		IconButton(self.actions,text='Cancel',command=self.cancel).pack(side='left',padx=3)
		self.trace = self.value.trace_add('write',self.preview); self.preview();self.initial_focus = self.entry

	def rgb(self) -> tuple[int, int, int]:
		r, g, b = self.winfo_rgb(self.value.get())
		return round(r / 257), round(g / 257), round(b / 257)

	def preview(self,*args: Any) -> None:
		if self.updating:return
		try:rgb=self.rgb()
		except tk.TclError:
			self.error.configure(text='Enter a valid color or choose a swatch.');return
		h,s,v=colorsys.rgb_to_hsv(*(channel/255 for channel in rgb))
		# An achromatic hex color has no hue; retain the user's chosen hue.
		if s==0:h=self.channels[0].get()/360
		self.updating=True
		try:
			for channel,value in zip(self.channels,(h*360,s*100,v*100)):channel.set(value)
			self.update_sample(rgb)
		finally:self.updating=False

	def update_sample(self, rgb: tuple[int,int,int]) -> None:
		self.sample.configure(background=self.value.get(),foreground='#000000' if sum(rgb)>380 else '#ffffff')
		for i,(label,channel) in enumerate(zip(self.channel_labels,self.channels)):
			label.configure(text=f'{channel.get():.0f}'+('°' if i==0 else '%'))
		self.error.configure(text='')

	def sliders(self, value: str | None = None) -> None:
		if self.updating:return
		h,s,v=(min(limit,max(0,channel.get()))/limit for channel,limit in zip(self.channels,(360,100,100)))
		rgb=tuple(round(channel*255) for channel in colorsys.hsv_to_rgb(h,s,v))
		self.updating=True
		try:
			self.value.set('#'+''.join(f'{channel:02x}' for channel in rgb))
			self.update_sample(rgb)
		finally:self.updating=False

	def accept(self) -> None:
		try:rgb=self.rgb()
		except tk.TclError:
			self.error.configure(text='Enter a valid color or choose a swatch.');return
		self.result = (rgb,'#'+''.join(f'{value:02x}' for value in rgb)); self.finish()

	def destroy(self) -> None:
		self.value.trace_remove('write',self.trace);self.swatches.clear()
		super().destroy()


def parent_or_default(parent: tk.Misc | None) -> tk.Misc:
	return parent if parent is not None else tk._get_default_root()


def message(title: str, text: str, choices: Sequence[tuple[str, str]], cancel_value: str | None = None,
	*, parent: tk.Misc | None = None, default: str | None = None) -> str | None:
	dialog = MessageDialog(parent_or_default(parent), title, text, choices, default, cancel_value)
	dialog.show()
	return dialog.result


def message_dialog(title: str, text: str, *, parent: tk.Misc | None = None, default: str | None = None) -> str:
	message(title, text, [('OK', 'ok')], 'ok', parent=parent, default=default)
	return 'ok'


def askyesno(title: str, text: str, *, parent: tk.Misc | None = None, default: str | None = None) -> bool:
	return message(title, text, [('Yes', 'yes'), ('No', 'no')], 'no', parent=parent, default=default) == 'yes'


def askyesnocancel(title: str, text: str, *, parent: tk.Misc | None = None, default: str | None = None) -> bool | None:
	choice = message(title, text, [('Yes', 'yes'), ('No', 'no'), ('Cancel', 'cancel')], 'cancel', parent=parent, default=default)
	return None if choice == 'cancel' else choice == 'yes'


def askstring(title: str, prompt: str, *, parent: tk.Misc | None = None, initialvalue: str = '', show: str | None = None) -> str | None:
	dialog = StringDialog(parent_or_default(parent), title, prompt, initialvalue, show)
	dialog.show()
	return dialog.result


def askcolor(color: str | None = None, *, parent: tk.Misc | None = None, title: str = 'Choose color') -> tuple[tuple[int, int, int] | None, str | None]:
	dialog = ColorDialog(parent_or_default(parent), title, color)
	dialog.show()
	return dialog.result


messagebox = SimpleNamespace(showinfo=message_dialog, showerror=message_dialog, askyesno=askyesno, askyesnocancel=askyesnocancel)
simpledialog = SimpleNamespace(askstring=askstring)
colorchooser = SimpleNamespace(askcolor=askcolor)
