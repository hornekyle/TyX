"""A small branded Tk window; only this process's main thread touches Tk."""
from __future__ import annotations
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
	import io


import base64
from importlib.resources import files
import json
from queue import SimpleQueue,Empty
import sys
from threading import Thread
from time import monotonic
import tkinter as tk
from tkinter import font

from tyx import __version__
from tyx.ui.completion_dispatch import gui_notifier


class SplashScreen:
	"""Retained canvas artwork with milestone progress and a moving highlight.

	Parameters
	----------
	root : tkinter.Tk
		Application interpreter owning the affected widgets.
	"""
	def __init__(self,root: tk.Tk) -> None:
		"""Initialize the splash screen.

		Parameters
		----------
		root : tk.Tk
			Root directory or owning application for this operation.
		"""
		self.root = root; self.closed = False; self.timer = None; self.value = 0; self.message = 'Starting...'; self.logo = None
		self.started = monotonic()
		from tyx.ui.splash.position import startup_area
		self.bounds = startup_area(root)
		scale=float(root.tk.call('tk','scaling'))/(96/72)
		self.scale = min(max(.8,scale),2.5,self.bounds[2]/600,self.bounds[3]/340)
		s=self.scale;self.width = round(560*s); self.height = round(300*s)
		root.title('Starting TyX');root.resizable(False,False)
		root.configure(background='#f8f3e7')
		x,y,width,height=self.bounds
		self.position = (x+(width-self.width)//2,y+(height-self.height)//2)
		root.geometry(f'{self.width}x{self.height}+{self.position[0]}+{self.position[1]}')
		self.canvas = tk.Canvas(root,width=self.width,height=self.height,background='#f8f3e7',highlightthickness=0,borderwidth=0)
		self.canvas.pack(fill='both',expand=True)
		c=self.canvas
		def rectangle(x1: int,y1: int,x2: int,y2: int,**options: Any) -> int:
			"""Return the rectangle for the init.

			Parameters
			----------
			x1 : int
				X1 used by this operation.
			y1 : int
				Y1 used by this operation.
			x2 : int
				X2 used by this operation.
			y2 : int
				Y2 used by this operation.
			**options : dict, optional
				Additional keyword options supplied to the underlying operation.

			Returns
			-------
			int
				The rectangle for the init.
			"""
			return c.create_rectangle(x1*s,y1*s,x2*s,y2*s,**options)
		face=font.nametofont('TkDefaultFont',root=root).actual('family')
		rectangle(0,0,560,5,fill='#e6e4df',outline='')
		rectangle(0,5,560,300,outline='#d0cdbd',width=1)
		c.create_polygon(440*s,5*s,560*s,5*s,560*s,126*s,fill='#eeece6',outline='')
		c.create_line(447*s,5*s,560*s,118*s,fill='#d8d6d0',width=1)
		try:
			data=files('tyx').joinpath('assets/tyx-128.png').read_bytes()
			original=tk.PhotoImage(master=root,data=base64.b64encode(data))
			self.logo=original.subsample(max(1,round(original.width()/(92*s))))
			c.create_image(100*s,127*s,image=self.logo)
		except (OSError,tk.TclError):c.create_text(100*s,127*s,text='TyX',fill='#283a50',font=(face,-round(64*s),'bold'))
		c.create_text(196*s,92*s,text='TyX',anchor='w',fill='#283a50',font=('serif',-round(40*s),'bold'))
		c.create_text(198*s,139*s,text='A workspace for\nTypst documents',anchor='w',justify='left',fill='#59626c',font=(face,-round(16*s)),width=310*s)
		self.status = c.create_text(36*s,216*s,text=self.message,anchor='w',fill='#394553',font=(face,-round(13*s)),width=488*s)
		c.create_line(39*s,242*s,521*s,242*s,fill='#d9d8d2',width=6*s,capstyle='round')
		self.bar = c.create_line(39*s,242*s,39*s,242*s,fill='#55779c',width=6*s,capstyle='round')
		self.shine = c.create_line(39*s,242*s,39*s,242*s,fill='#c4d2e2',width=3*s,capstyle='round',state='hidden')
		c.create_text(36*s,276*s,text='TyX',anchor='w',fill='#626871',font=(face,-round(11*s),'bold'))
		c.create_text(524*s,276*s,text=__version__,anchor='e',fill='#626871',font=(face,-round(11*s)))

	def progress(self,value: int,message: str) -> None:
		"""Progress the splash screen.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		message : str
			User-facing or diagnostic message for the operation.
		"""
		if self.closed:return
		value=max(self.value,max(0,min(100,int(value))))
		if value!=self.value:
			self.value=value;s=self.scale
			self.canvas.coords(self.bar,39*s,242*s,(39+482*value/100)*s,242*s)
		if message!=self.message:
			self.message=message;self.canvas.itemconfigure(self.status,text=message)
		if self.timer is None and 482*self.value/100>24:self.animate()

	def deliver(self,messages: SimpleQueue) -> None:
		"""Consume progress and EOF after the reader signals new data.

		Parameters
		----------
		messages : SimpleQueue
			Messages used by this operation.
		"""
		if self.closed:return
		last=None;finished=False
		while True:
			try:message=messages.get_nowait()
			except Empty:break
			if message is None:finished=True;break
			last=message
		if last is not None:self.progress(*last)
		if finished:self.close()

	def animate(self) -> None:
		"""Advance only the visible moving highlight (not startup work)."""
		self.timer=None
		if self.closed:return
		s=self.scale;length=482*self.value/100
		left=((monotonic()-self.started)*.65%1)*(length-24)
		self.canvas.itemconfigure(self.shine,state='normal')
		self.canvas.coords(self.shine,(39+left)*s,242*s,(63+left)*s,242*s)
		self.timer=self.root.after(30,self.animate)

	def close(self) -> None:
		"""Close the splash screen and release its resources."""
		if self.closed:return
		self.closed=True
		if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
		self.root.destroy();self.logo=None


def receive(stream: io.StringIO,messages: SimpleQueue,notify: Callable[[],None]) -> None:
	"""Read parent progress/EOF off the UI thread, without touching Tk.

	Parameters
	----------
	stream : file-like object
		Readable text stream connected to the parent or child process.
	messages : queue.Queue
		Thread-safe queue receiving progress messages from the parent
		stream.
	notify : callable
		Wake the Tk thread after a message or end of stream.
	"""
	try:
		for line in stream:
			try:
				value,message=json.loads(line)
				if isinstance(value,(int,float)) and isinstance(message,str):
					messages.put((int(value),message[:100]));notify()
			except (ValueError,TypeError,OverflowError):continue
	finally:messages.put(None);notify()


def main() -> None:
	"""Run the window entry point."""
	messages=SimpleQueue()
	root=tk.Tk(baseName='tyx-splash',className='TyXSplash')
	root.withdraw();root.overrideredirect(True)
	if root.tk.call('tk','windowingsystem')=='x11':
		try:root.wm_attributes('-type','splash')
		except tk.TclError:pass
	screen=SplashScreen(root)
	# Publish the immutable placement before displaying any pixels.
	if sys.stdout is not None:print(json.dumps(screen.bounds),flush=True)
	root.protocol('WM_DELETE_WINDOW',screen.close)
	notify=gui_notifier(root,lambda:screen.deliver(messages))
	Thread(target=receive,args=(sys.stdin,messages,notify),name='startup progress',daemon=True).start()
	root.deiconify();root.mainloop()
