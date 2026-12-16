"""Local PDF controls and a virtual, tiled page canvas."""
from __future__ import annotations
from io import BytesIO
from math import ceil
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from PIL import Image, ImageTk
from tyx.core.pdf_layout import PdfLayout, page_layout
from tyx.services.pdf import PdfService, PdfLink, TILE_SIZE, Tile
from tyx.ui.icons import IconButton
from tyx.ui.toolbar import Tooltip
from tyx.settings.zoom import ZOOM_STEP, normalize_zoom

if TYPE_CHECKING:
	from tyx.ui.workspace.canvas_view import CanvasView


class PdfPane(ttk.Frame):
	ZOOM_DELAY_MS = 300
	PIXELS_PER_UNIT = 96/72
	LOADING_MESSAGE = 'Loading PDF…'

	def __init__(self, parent: tk.Misc, view: CanvasView, service: PdfService) -> None:
		"""Initialize the PDF pane.

		Parameters
		----------
		parent : tk.Misc
			Parent widget or controller that owns the created resource.
		view : CanvasView
			View displaying the document or resource.
		service : PdfService
			Service used by this operation.
		"""
		super().__init__(parent);self.view=view;self.service=service;self.closed=False
		self.continuous=tk.BooleanVar(self,value=True);self.multiple=tk.BooleanVar(self,value=False)
		self.zoom_mode=tk.StringVar(self,value='Fit page');self.percent=100.0
		self.page=tk.StringVar(self,value='1');self.current=0;self.version=-1;self.control_error='';self.message_text=self.LOADING_MESSAGE
		self.layout=PdfLayout((),(),(),1,1,1);self.offset=0.0
		self.photos: dict[Tile,ImageTk.PhotoImage]={};self.origins: dict[Tile,tuple[int,int]]={};self.visible_tiles: tuple[Tile,...]=()
		self.outline_state: object=None
		self.paint_state: object=None;self.layout_timer: str | None=None;self.paint_timer: str | None=None
		self.timer: str | None=None
		self.zoom_timer: str | None=None;self.zooming=False;self.wheel_remainder=0.0;self.page_wheel_remainder=0.0
		self.columnconfigure(0,weight=1);self.rowconfigure(1,weight=1)
		self.message=ttk.Label(self,text=self.LOADING_MESSAGE,wraplength=600)
		self.message.grid(row=0,column=0,columnspan=2,sticky='w',padx=4)
		self.canvas=tk.Canvas(self,background='#7f7f7f',highlightthickness=0,takefocus=True)
		self.canvas.grid(row=1,column=0,sticky='nsew')
		self.vertical=ttk.Scrollbar(self,orient='vertical',command=self.scroll)
		self.vertical.grid(row=1,column=1,sticky='ns')
		self.horizontal=ttk.Scrollbar(self,orient='horizontal',command=self.scroll_x)
		self.horizontal.grid(row=2,column=0,sticky='ew')
		self.canvas.configure(yscrollcommand=self.vertical.set,xscrollcommand=self.horizontal.set)
		self.canvas.bind('<Button-1>',self.follow_link)
		self.canvas.bind('<Motion>',self.hover_link)
		self.canvas.bind('<Leave>',lambda event:self.canvas.configure(cursor=''))
		self.canvas.bind('<Configure>',self.schedule_layout)
		self.canvas.bind('<Map>',self.schedule_layout)
		self.canvas.bind('<MouseWheel>',self.wheel);self.canvas.bind('<Button-4>',lambda e:self.wheel(e,-1));self.canvas.bind('<Button-5>',lambda e:self.wheel(e,1))
		for key,direction in (('<Next>',1),('<Prior>',-1),('<Right>',1),('<Left>',-1)):
			self.canvas.bind(key,lambda e,d=direction:self.turn(d))
		for key,direction in (('<Down>',1),('<Up>',-1)):
			self.canvas.bind(key,lambda e,d=direction:self.scroll('scroll',str(d),'units'))
		self.canvas.bind('<Home>',lambda e:self.go(0));self.canvas.bind('<End>',lambda e:self.go(len(self.layout.pages)-1))
		self.service.listeners.add(self.wake)
		self.canvas.bind('<Unmap>',self.unmap,add=True)
		self.wake()

	def link_at(self, x: float, y: float) -> PdfLink | None:
		"""Hit-test only internal links against the displayed page geometry.

		Parameters
		----------
		x : float
			Canvas-relative horizontal pointer coordinate.
		y : float
			Canvas-relative vertical pointer coordinate.

		Returns
		-------
		PdfLink or None
			Internal destination under the pointer, if any.
		"""
		info=self.service.info
		if info is None or not info.links or not self.layout.pages:return None
		x=self.canvas.canvasx(x);y=self.canvas.canvasy(y)+self.offset
		for box in self.layout.visible(y,y+1):
			if not self.continuous.get() and box.row!=self.layout.pages[self.current].row:continue
			if not box.x<=x<=box.x+box.width or box.page>=len(info.links):continue
			px=(x-box.x)/self.layout.scale;py=(y-box.y)/self.layout.scale
			for link in info.links[box.page]:
				x0,y0,x1,y1=link.rect
				if x0<=px<=x1 and y0<=py<=y1:return link
		return None

	def follow_link(self, event: tk.Event) -> str | None:
		"""Follow the link.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		link=self.link_at(event.x,event.y)
		if link is None:return None
		self.view.root_application.workspace.focus(self.view)
		self.go(link.page,link.position);self.canvas.focus_set()
		return 'break'

	def hover_link(self, event: tk.Event) -> None:
		"""Update pointer feedback for a link under the mouse.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		cursor='hand2' if self.link_at(event.x,event.y) is not None else ''
		if self.canvas.cget('cursor')!=cursor:self.canvas.configure(cursor=cursor)

	def create_controls(self, toolbar: ttk.Frame) -> None:
		"""Create the controls.

		Parameters
		----------
		toolbar : ttk.Frame
			Toolbar used by this operation.
		"""
		tools=self.controls=ttk.Frame(toolbar);tools.pack(side='left',fill='x',expand=True)
		for title,action,direction in (('Previous row','back',-1),('Next row','forward',1)):
			button=IconButton(tools,text='',padding=1,icon_action=action,command=lambda d=direction:self.turn(d));button.pack(side='left');Tooltip(button,title)
		self.page_entry=ttk.Entry(tools,textvariable=self.page,width=4);self.page_entry.pack(side='left')
		self.page_entry.bind('<Return>',lambda e:self.go_entry());Tooltip(self.page_entry,'Page number')
		self.count=ttk.Label(tools,text='/ …');self.count.pack(side='left',padx=3)
		self.reload_button=reload_button=IconButton(tools,text='',padding=1,icon_action='reset',command=self.service.reload);reload_button.pack(side='left');Tooltip(reload_button,'Reload PDF')
		self.continuous_button=ttk.Checkbutton(tools,text='Continuous',variable=self.continuous,command=self.schedule_layout);self.continuous_button.pack(side='left',padx=(6,0));Tooltip(self.continuous_button,'Continuous scrolling')
		self.multiple_button=ttk.Checkbutton(tools,text='Side by side',variable=self.multiple,command=self.schedule_layout);self.multiple_button.pack(side='left');Tooltip(self.multiple_button,'Side by side')
		self.zoom_entry=ttk.Combobox(tools,textvariable=self.zoom_mode,width=10,values=('Fit page','Fit height','Fit width',*(f'{100+i*ZOOM_STEP}%' for i in range(-3,4))))
		Tooltip(self.zoom_entry,'Zoom: fit mode or percentage')
		self.zoom_entry.pack(side='left',padx=6);self.zoom_entry.bind('<<ComboboxSelected>>',self.zoom_changed);self.zoom_entry.bind('<Return>',self.zoom_changed)

	def zoom_changed(self, event: tk.Event | None=None, *, defer: bool=False) -> str:
		"""Handle changes to the zoom.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		defer : bool, optional
			Whether to enable defer for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		value=self.zoom_mode.get().strip()
		if value not in ('Fit page','Fit width','Fit height'):
			try:
				percent=float(value.rstrip('%'))
				if not 10<=percent<=1600:raise ValueError
			except ValueError:
				self.control_error='Use Fit page, Fit height, Fit width, or a percentage from 10 to 1600.';return 'break'
			self.percent=normalize_zoom(percent,minimum=10,maximum=1600);self.zoom_mode.set(f'{self.percent:g}%')
		if not defer:
			if self.zoom_timer is not None:self.after_cancel(self.zoom_timer)
			self.zoom_timer=None;self.zooming=False
		self.control_error='';self.schedule_layout();return 'break'

	def set_zoom(self, percent: float, *, defer: bool=False) -> None:
		"""Set the zoom.

		Parameters
		----------
		percent : float
			Percent used by this operation.
		defer : bool, optional
			Whether to enable defer for this operation.
		"""
		self.zoom_mode.set(f'{normalize_zoom(percent,minimum=10,maximum=1600)}%');self.zoom_changed(defer=defer)

	def schedule_layout(self, event: tk.Event | None=None) -> None:
		"""Schedule the layout.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closed:return
		if self.layout_timer is not None:self.after_cancel(self.layout_timer)
		self.layout_timer=self.after(70,self.relayout)

	def relayout(self) -> None:
		"""Recompute page positions after viewport or zoom changes."""
		if self.layout_timer is not None:self.after_cancel(self.layout_timer)
		self.layout_timer=None
		info=self.service.info
		if self.closed or info is None or self.canvas.winfo_width()<40:return
		anchor=0.0
		if self.current<len(self.layout.pages):
			old=self.layout.pages[self.current];anchor=max(0,(self.canvas.canvasy(0)+self.offset-old.y)/old.height)
		self.current=max(0,min(self.current,len(info.sizes)-1))
		self.layout=page_layout(info.sizes,self.canvas.winfo_width(),self.canvas.winfo_height(),self.zoom_mode.get(),self.percent,self.multiple.get(),pixels_per_unit=self.PIXELS_PER_UNIT)
		self.view.zoom=round(self.layout.scale*100/self.PIXELS_PER_UNIT)
		root=self.view.root_application
		if self.view is root.active_view:root.zoom_value.set(self.view.zoom);root.zoom_text.set(f'{self.view.zoom}%')
		self.offset=0 if self.continuous.get() else self.layout.row_tops[self.layout.pages[self.current].row]-16
		row=self.layout.rows[self.layout.pages[self.current].row]
		height=self.layout.height if self.continuous.get() else max(self.canvas.winfo_height(),max(self.layout.pages[p].height for p in row)+32)
		self.canvas.configure(scrollregion=(0,0,self.layout.width,height))
		self.canvas.yview_moveto((self.layout.pages[self.current].y-self.offset-16+anchor*self.layout.pages[self.current].height)/height)
		self.page.set(str(self.current+1));self.update_count()
		self.paint_state=None;self.paint()

	def update_count(self) -> None:
		"""Update PDF page count after a geometry change."""
		if self.service.info is not None:self.count.configure(text=f'/ {len(self.service.info.sizes)}')

	def go_entry(self) -> str:
		"""Return the go entry for the PDF pane.

		Returns
		-------
		str
			The go entry for the PDF pane.
		"""
		try:self.go(int(self.page.get())-1)
		except ValueError:self.page.set(str(self.current+1))
		return 'break'

	def go(self, page: int, position: tuple[float,float] | None=None) -> str:
		"""Return the go for the PDF pane.

		Parameters
		----------
		page : int
			Page number or page object to display or inspect.
		position : tuple[float, float] | None, optional
			Position at which the operation applies.

		Returns
		-------
		str
			The go for the PDF pane.
		"""
		if self.layout.pages:
			self.current=max(0,min(page,len(self.layout.pages)-1))
			# Explicit navigation starts at the top of the selected row.
			self.canvas.yview_moveto(0);self.layout=PdfLayout((),(),(),1,1,1)
			self.relayout()
			if position is not None:
				box=self.layout.pages[self.current]
				# Use the declared scroll region, which also includes unpainted pages.
				values=self.tk.splitlist(self.canvas.cget('scrollregion'))
				height=max(1,float(values[3]));width=max(1,float(values[2]))
				x=min(max(0,position[0]*self.layout.scale),box.width);y=min(max(0,position[1]*self.layout.scale),box.height)
				self.canvas.yview_moveto(max(0,box.y-self.offset+y-16)/height)
				if box.width>self.canvas.winfo_width():self.canvas.xview_moveto(max(0,box.x+x-16)/width)
				self.schedule_paint()
		return 'break'

	def turn(self, direction: int) -> str:
		"""Return the turn for the PDF pane.

		Parameters
		----------
		direction : int
			Direction of traversal, movement or replay.

		Returns
		-------
		str
			The turn for the PDF pane.
		"""
		if self.layout.pages:
			row=self.layout.pages[self.current].row
			target=max(0,min(row+direction,len(self.layout.rows)-1))
			if target!=row:self.go(self.layout.rows[target][0])
		return 'break'

	def scroll(self, *args: str) -> str:
		"""Scroll the PDF pane.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.canvas.yview(*args);self.schedule_paint();return 'break'

	def scroll_x(self, *args: str) -> None:
		"""Scroll the x.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		"""
		self.canvas.xview(*args);self.schedule_paint()

	def wheel(self, event: tk.Event, direction: int | None=None) -> str:
		"""Return the wheel for the PDF pane.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		direction : int | None, optional
			Direction of traversal, movement or replay.

		Returns
		-------
		str
			The wheel for the PDF pane.
		"""
		steps=-direction if direction is not None else event.delta/(4 if self.tk.call('tk','windowingsystem')=='aqua' else 120)
		if not steps:return 'break'
		if event.state & 4:
			self.page_wheel_remainder=0.0
			if self.wheel_remainder*steps<0:self.wheel_remainder=0.0
			self.wheel_remainder+=steps;whole=int(self.wheel_remainder);self.wheel_remainder-=whole
			if whole:
				base=self.percent if self.zoom_mode.get().endswith('%') else self.layout.scale*100/self.PIXELS_PER_UNIT
				target=normalize_zoom(base+whole*ZOOM_STEP,minimum=10,maximum=1600)
				if target==base and not self.zooming:return 'break'
				self.zooming=True
				if self.zoom_timer is not None:self.after_cancel(self.zoom_timer)
				self.set_zoom(target,defer=True);self.service.request(self,());self.relayout()
				self.zoom_timer=self.after(self.ZOOM_DELAY_MS,self.finish_zoom)
		elif not self.continuous.get():
			if self.page_wheel_remainder*steps<0:self.page_wheel_remainder=0.0
			self.page_wheel_remainder+=steps;whole=int(self.page_wheel_remainder);self.page_wheel_remainder-=whole
			if whole:self.turn(-whole)
		else:
			self.page_wheel_remainder=0.0
			if direction is None:direction=-1 if event.delta>0 else 1
			self.scroll('scroll',str(direction*3),'units')
		return 'break'

	def finish_zoom(self) -> None:
		"""Finish the zoom."""
		if self.zoom_timer is not None:self.after_cancel(self.zoom_timer)
		self.zoom_timer=None
		if self.closed:return
		self.zooming=False
		if self.canvas.winfo_ismapped():self.paint()

	def schedule_paint(self) -> None:
		"""Schedule the paint."""
		if self.paint_timer is None and not self.closed:self.paint_timer=self.after_idle(self.paint)

	def paint(self) -> None:
		"""Paint the PDF pane."""
		if self.paint_timer is not None:self.after_cancel(self.paint_timer)
		self.paint_timer=None
		if self.closed or not self.layout.pages:return
		left=self.canvas.canvasx(0);top=self.canvas.canvasy(0)+self.offset
		right=left+self.canvas.winfo_width();bottom=top+self.canvas.winfo_height()
		boxes=self.layout.visible(top,bottom)
		if not self.continuous.get():boxes=tuple(box for box in boxes if box.row==self.layout.pages[self.current].row)
		if boxes and self.continuous.get():
			# A sliver of the preceding page must not override an explicit jump.
			primary=max(boxes,key=lambda box:(max(0,min(bottom,box.y+box.height)-max(top,box.y))*max(0,min(right,box.x+box.width)-max(left,box.x)),box.page==self.current))
			self.current=primary.page;self.page.set(str(self.current+1))
		self.canvas.delete('all');photos={};origins={};wanted=[]
		scale=round(self.layout.scale,6)
		for box in boxes:
			self.canvas.create_rectangle(box.x,box.y-self.offset,box.x+box.width,box.y-self.offset+box.height,fill='white',outline='black',tags='page')
			if self.zooming or box.x>right or box.x+box.width<left:continue
			for y in range(max(0,int((top-box.y)//TILE_SIZE)),ceil(min(box.height,bottom-box.y)/TILE_SIZE)):
				for x in range(max(0,int((left-box.x)//TILE_SIZE)),ceil(min(box.width,right-box.x)/TILE_SIZE)):
					key=(box.page,scale,x*TILE_SIZE,y*TILE_SIZE);wanted.append(key)
					result=self.service.cache.get(key)
					photo=self.photos.get(key)
					shared=self.view.root_application.shared_images
					shared_key=(self.service.version,key)
					resource=shared.get(self.service,shared_key)
					if photo is None and resource is None and result is not None:
						resource=shared.image(self.service,shared_key,lambda:Image.open(BytesIO(result[0])),origin=(result[1],result[2]))
					if photo is None and resource is not None:photo=resource.photo
					if photo is not None:
						photos[key]=photo
						px,py=resource.origin if resource is not None else (result[1],result[2]) if result is not None else self.origins.get(key,(key[2],key[3]))
						origins[key]=(px,py)
						self.canvas.create_image(box.x+px,box.y-self.offset+py,image=photo,anchor='nw',tags='tile')
		self.photos=photos;self.origins=origins;self.visible_tiles=tuple(wanted);self.service.request(self,tuple(key for key in self.visible_tiles if key not in self.photos))
		self.paint_state=self.tile_state()

	def tile_state(self) -> object:
		"""Return the tile state for the PDF pane.

		Returns
		-------
		object
			The tile state for the PDF pane.
		"""
		return tuple((key,key in self.service.cache,key in self.service.failed) for key in self.visible_tiles)

	def unmap(self,event=None) -> None:
		"""Drop tile requests when this view becomes hidden."""
		self.service.requests.pop(self,None)

	def wake(self) -> None:
		"""Schedule delivery only for explicitly requested PDF work."""
		if not self.closed and self.timer is None:self.timer=self.after_idle(self.poll)

	def poll(self) -> None:
		"""Collect completed PDF pane work and dispatch pending results."""
		self.timer=None
		if self.closed:return
		self.service.poll()
		if self.service.version!=self.version:
			self.version=self.service.version;self.view.root_application.shared_images.advance(self.service,self.version);self.photos.clear();self.relayout()
		elif self.canvas.winfo_ismapped() and self.tile_state()!=self.paint_state:self.paint()
		state=(self.service.version,self.service.error)
		if self.view is self.view.root_application.active_view and state!=self.outline_state:
			self.view.root_application.refresh_index();self.view.root_application.update_reference_access()
		if not self.canvas.winfo_ismapped():self.service.requests.pop(self,None)
		error=self.control_error or self.service.error or next((self.service.failed[key] for key in self.visible_tiles if key in self.service.failed),'')
		message=error if error else '' if self.service.info is not None else self.LOADING_MESSAGE
		if message!=self.message_text:
			self.message.configure(text=message);self.message_text=message
			if message:self.message.grid()
			else:self.message.grid_remove()
		future = self.service.future
		if future is not None and getattr(self, '_watched_future', None) is not future:
			from tyx.ui.completion_dispatch import watch_completion
			self._watched_future = future
			def completed(result):
				if self._watched_future is result:
					self._watched_future = None
					self.wake()
			watch_completion(self, future, completed)
		elif future is None:self._watched_future = None

	def destroy(self) -> None:
		"""Destroy the PDF pane and release its resources."""
		self.closed=True
		self.service.listeners.discard(self.wake)
		for timer in (self.timer,self.layout_timer,self.paint_timer,self.zoom_timer):
			if timer is not None:self.after_cancel(timer)
		self.service.requests.pop(self,None);self.photos.clear()
		if hasattr(self,'controls') and self.controls.winfo_exists():self.controls.destroy()
		super().destroy()
