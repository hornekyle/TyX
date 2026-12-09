"""Movable horizontal toolbar bands, independent of document and view state."""
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING
import re
import tkinter as tk
from tkinter import ttk
from tyx.ui.menus import Menu
from tyx.ui.toolbar import Tooltip
from tyx.ui.themes.surfaces import register_surface

if TYPE_CHECKING:
	from tyx.ui.app import Application


class ToolbarBand(tk.Frame):
	def __init__(self, host: ToolbarDock, name: str, title: str) -> None:
		"""Initialize the toolbar band.

		Parameters
		----------
		host : ToolbarDock
			Host used by this operation.
		name : str
			Name of the requested item, field or resource.
		title : str
			Title shown for the dialog, document or navigation item.
		"""
		super().__init__(host.app,borderwidth=0)
		register_surface(self)
		self.host=host;self.name=name;self.title=title;self.floating=False;self.visible=True
		self.origin=None;self.dragged=False
		self.grip_image=tk.PhotoImage(master=self,width=8,height=18)
		for x in (1,5):
			for y in (3,7,11,15):self.grip_image.put('#666666',to=(x,y,x+2,y+2))
		self.grip=ttk.Label(self,image=self.grip_image,padding=(3,2),cursor='fleur')
		self.grip.pack(side='left',fill='y')
		Tooltip(self.grip,'Drag to move toolbar; right-click for docking and locking')
		self.grip.bind('<ButtonPress-1>',self.press)
		self.grip.bind('<B1-Motion>',self.motion)
		self.grip.bind('<ButtonRelease-1>',self.release)
		self.menu=Menu(self,tearoff=False)
		self.menu.add_checkbutton(label='Lock toolbar location',variable=host.locked,command=host.lock_changed)
		self.menu.add_separator()
		for edge in ('top','bottom','floating'):
			self.menu.add_command(label='Float toolbar' if edge=='floating' else 'Dock '+edge,command=lambda e=edge:host.move(self.name,e))
		self.grip.bind('<Button-3>',self.popup)
		self.close_command=self.register(lambda:host.move(self.name,'top',force=True))
		self.bind('<Configure>',self.configured,add=True)

	def popup(self, event: tk.Event) -> None:
		"""Popup the toolbar band.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		for i in range(2,5):self.menu.entryconfigure(i,state='disabled' if self.host.locked.get() else 'normal')
		self.menu.tk_popup(event.x_root,event.y_root)

	def press(self, event: tk.Event) -> None:
		"""Press the toolbar band.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.host.locked.get():return
		self.origin=(event.x_root,event.y_root);self.dragged=False

	def motion(self, event: tk.Event) -> None:
		"""Motion the toolbar band.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.origin is None or self.host.locked.get():return
		if abs(event.x_root-self.origin[0])+abs(event.y_root-self.origin[1])<5:return
		self.dragged=True
		self.host.preview(self,event.x_root,event.y_root)

	def release(self, event: tk.Event) -> None:
		"""Release the toolbar band.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		self.host.hide_preview()
		if self.origin is not None and self.dragged and not self.host.locked.get():
			edge,row,order=self.host.target(self,event.x_root,event.y_root)
			self.host.move(self.name,edge,row,order,event.x_root,event.y_root)
		self.origin=None;self.dragged=False

	def configured(self, event: tk.Event) -> None:
		"""Update the toolbar band after its widget geometry changes.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget is not self or not self.floating or self.host.closed:return
		self.host.positions[self.name]['geometry']=str(self.tk.call('wm','geometry',self._w))
		self.host.queue_save()


class ToolbarDock:
	def __init__(self, app: Application) -> None:
		"""Initialize the toolbar dock.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app=app;self.closed=False;self.timer=None;self.ghost=None
		self.positions={name:dict(value) for name,value in app.preferences.toolbar_layout.items()}
		self.locked=app.toolbar_location_locked
		self.edges={edge:ttk.Frame(app) for edge in ('top','bottom')}
		self.edges['top'].pack(fill='x')
		self.rows={}
		for edge,frame in self.edges.items():
			for row in (0,1):self.rows[edge,row]=ttk.Frame(frame)
		self.bands={name:ToolbarBand(self,name,title) for name,title in (('main','Main toolbar'),('tabs','Open files'))}
		self.bands['main'].visible=app.toolbar_visible.get()

	def start(self) -> None:
		"""Start the toolbar dock."""
		self.edges['bottom'].pack(side='bottom',fill='x',before=self.app.dock_host)
		self.layout()

	def layout(self) -> None:
		"""Layout the toolbar dock."""
		for band in self.bands.values():
			if band.floating:
				band.tk.call('wm','forget',band._w);band.floating=False
			band.pack_forget()
		for frame in self.rows.values():frame.pack_forget()
		for edge in ('top','bottom'):
			for row in (0,1):
				items=[(name,band) for name,band in self.bands.items() if band.visible and self.positions[name]['edge']==edge and self.positions[name]['row']==row]
				if not items:continue
				frame=self.rows[edge,row];frame.pack(fill='x')
				for name,band in sorted(items,key=lambda item:self.positions[item[0]]['order']):
					band.pack(in_=frame,side='left',fill='both',expand=name=='tabs')
		for name,band in self.bands.items():
			if not band.visible or self.positions[name]['edge']!='floating':continue
			band.tk.call('wm','manage',band._w);band.floating=True
			band.tk.call('wm','title',band._w,band.title)
			band.tk.call('wm','transient',band._w,self.app._w)
			geometry=self.positions[name]['geometry'] or f'{max(300,band.winfo_reqwidth())}x{max(28,band.winfo_reqheight())}+80+80'
			# Recover toolbars saved on a monitor that is no longer attached.
			match=re.fullmatch(r'(\d+)x(\d+)([+-]\d+)([+-]\d+)',geometry)
			if match:
				width,height,x,y=map(int,match.groups())
				width=min(width,self.app.winfo_screenwidth());height=min(height,self.app.winfo_screenheight())
				x=max(0,min(x,self.app.winfo_screenwidth()-width));y=max(0,min(y,self.app.winfo_screenheight()-height))
				geometry=f'{width}x{height}+{x}+{y}'
			band.tk.call('wm','geometry',band._w,geometry)
			band.tk.call('wm','protocol',band._w,'WM_DELETE_WINDOW',band.close_command)
		self.update_lock()

	def move(self, name: str, edge: str, row: int=0, order: int=0, x: int | None=None, y: int | None=None, force: bool=False) -> None:
		"""Move the toolbar dock.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		edge : str
			Dock edge used for placement.
		row : int, optional
			Row index or item identifier used by the layout.
		order : int, optional
			Order used by this operation.
		x : int | None, optional
			Horizontal position in the coordinate system of the operation.
		y : int | None, optional
			Vertical position in the coordinate system of the operation.
		force : bool, optional
			Whether to perform the operation despite an existing cached state.
		"""
		if self.locked.get() and not force:return
		if edge not in ('top','bottom','floating') or row not in (0,1):raise ValueError('Invalid toolbar destination.')
		position=self.positions[name];position.update(edge=edge,row=row,order=order)
		for other,value in self.positions.items():
			if other!=name and value['edge']==edge and value['row']==row:value['order']=1-order
		if edge=='floating' and x is not None and y is not None:
			band=self.bands[name]
			position['geometry']=f'{max(300,band.winfo_width())}x{max(28,band.winfo_reqheight())}+{max(0,x-12)}+{max(0,y-12)}'
		self.layout();self.save()

	def set_visible(self, name: str, visible: bool) -> None:
		"""Set the visible.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		visible : bool
			Whether the associated view or control is visible.
		"""
		if self.bands[name].visible!=visible:
			self.bands[name].visible=visible;self.layout()

	def target(self, band: ToolbarBand, x: int, y: int) -> tuple[str,int,int]:
		"""Return the target for the toolbar dock.

		Parameters
		----------
		band : ToolbarBand
			Band used by this operation.
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.

		Returns
		-------
		tuple[str, int, int]
			The target for the toolbar dock.
		"""
		left,top=self.app.winfo_rootx(),self.app.winfo_rooty()
		width,height=self.app.winfo_width(),self.app.winfo_height()
		if left<=x<=left+width and top<=y<=top+height:
			for (edge,row),frame in self.rows.items():
				if frame.winfo_ismapped() and frame.winfo_rooty()<=y<=frame.winfo_rooty()+frame.winfo_height():
					other=next((b for b in self.bands.values() if b is not band and b.visible and self.positions[b.name]['edge']==edge and self.positions[b.name]['row']==row),None)
					order=0 if other is None or x<other.winfo_rootx()+other.winfo_width()/2 else 1
					return edge,row,order
			if y<top+100 or y>top+height-100:
				edge='top' if y<top+height/2 else 'bottom'
				occupied={value['row'] for name,value in self.positions.items() if name!=band.name and value['edge']==edge}
				return edge,0 if 0 not in occupied else 1,0
		return 'floating',0,0

	def preview(self, band: ToolbarBand, x: int, y: int) -> None:
		"""Preview the toolbar dock.

		Parameters
		----------
		band : ToolbarBand
			Band used by this operation.
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.
		"""
		if self.ghost is None:
			self.ghost=tk.Toplevel(self.app);self.ghost.withdraw();self.ghost.overrideredirect(True)
			self.ghost_label=ttk.Label(self.ghost,padding=6,relief='solid');self.ghost_label.pack()
		edge,row,order=self.target(band,x,y)
		self.ghost_label.configure(text=f'{band.title} — '+('Float' if edge=='floating' else f'{edge.title()}, row {row+1}'))
		self.ghost.geometry(f'+{max(0,x+18)}+{max(0,y+18)}');self.ghost.deiconify();self.ghost.lift()

	def hide_preview(self) -> None:
		"""Hide the preview."""
		if self.ghost is not None:self.ghost.withdraw()

	def update_lock(self) -> None:
		"""Update the lock."""
		for band in self.bands.values():
			band.grip.configure(cursor='arrow' if self.locked.get() else 'fleur')
			band.origin=None
			if band.floating:band.tk.call('wm','overrideredirect',band._w,self.locked.get())
		self.hide_preview()

	def lock_changed(self) -> None:
		"""Handle changes to the lock."""
		self.update_lock();self.save()

	def queue_save(self) -> None:
		"""Queue the save."""
		if self.timer is not None:self.app.after_cancel(self.timer)
		self.timer=self.app.after(200,self.save)

	def save(self) -> None:
		"""Save the toolbar dock."""
		if self.timer is not None:self.app.after_cancel(self.timer);self.timer=None
		try:
			current=self.app.preferences.snapshot().workspace
			self.app.preferences.update(workspace=replace(current,toolbar_layout={name:dict(value) for name,value in self.positions.items()},toolbars_locked=self.locked.get()))
		except (OSError,ValueError) as error:
			if not self.closed:self.app.status.set(f'Could not save toolbar locations: {error}')

	def close(self) -> None:
		"""Close the toolbar dock and release its resources."""
		if self.timer is not None:self.save()
		self.closed=True
		if self.ghost is not None:self.ghost.destroy();self.ghost=None
