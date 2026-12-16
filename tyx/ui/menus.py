"""Themed, retained-canvas application menus and context menus.

A session reuses its popup windows while switching menus. Pointer motion
only updates the old/new row highlights; menu contents are rebuilt only
when their model or theme changes. No hover-time native menu styling is
performed.
"""
from __future__ import annotations
from typing import Any, Iterator, NamedTuple, TYPE_CHECKING

if TYPE_CHECKING:
	import types
	import tyx.ui.app
	import tyx.ui.workspace.view


import time
from contextlib import contextmanager
from collections import OrderedDict
import tkinter as tk
from tkinter import ttk,font
from tyx.ui.menu_icons import menu_icon, icon_png


class MenuFace(NamedTuple):
	family: str
	size: int
	weight: str
	slant: str
	underline: bool
	overstrike: bool


class MenuAppearance(NamedTuple):
	face: MenuFace
	background: str
	foreground: str
	selected_background: str
	selected_foreground: str
	disabled_foreground: str
	border: str


def appearance(root: tyx.ui.app.Application) -> MenuAppearance:
	"""Return the appearance for the menus.

	Parameters
	----------
	root : tyx.ui.app.Application
		Root directory or owning application for this operation.

	Returns
	-------
	MenuAppearance
		The appearance for the menus.
	"""
	style=ttk.Style(root)
	face=style.lookup('TLabel','font') or 'TkDefaultFont'
	# Preserve requested metrics of named fonts, including live KDE updates.
	operation='configure' if str(face) in root.tk.splitlist(root.tk.call('font','names')) else 'actual'
	actual=root.tk.splitlist(root.tk.call('font',operation,face))
	values=dict(zip(actual[::2],actual[1::2]))
	face=MenuFace(str(values['-family']),int(values['-size']),str(values['-weight']),str(values['-slant']),
		bool(root.tk.getboolean(values['-underline'])),bool(root.tk.getboolean(values['-overstrike'])))
	return MenuAppearance(face,style.lookup('TFrame','background') or '#d9d9d9',
		style.lookup('TLabel','foreground') or '#202020',
		style.lookup('Treeview','background',('selected',)) or '#336699',
		style.lookup('Treeview','foreground',('selected',)) or '#ffffff',
		style.lookup('TLabel','foreground',('disabled',)) or '#808080',
		style.lookup('TEntry','bordercolor') or '#888888')


def menu_font(root: MenuBar|Popup,face: MenuFace) -> font.Font:
	"""Return the menu font for the menus.

	Parameters
	----------
	root : MenuBar | Popup
		Root directory or owning application for this operation.
	face : MenuFace
		Face used by this operation.

	Returns
	-------
	font.Font
		The menu font for the menus.
	"""
	return font.Font(root=root,family=face[0],size=face[1],weight=face[2],slant=face[3],underline=face.underline,overstrike=face.overstrike)


def session(root: tyx.ui.app.Application) -> MenuSession:
	"""Return the session for the menus.

	Parameters
	----------
	root : tyx.ui.app.Application
		Root directory or owning application for this operation.

	Returns
	-------
	MenuSession
		The session for the menus.
	"""
	if not hasattr(root,'_menu_session'):root._menu_session=MenuSession(root)
	return root._menu_session


class Menu(tk.Frame):
	"""Menu model with a Tk-compatible item API, icons and optional descriptions.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	**options : dict, optional
		Tk construction/configuration options forwarded to the underlying
		widget.
	"""
	is_menu_model=True
	def __init__(self,master: tk.Misc,**options: Any) -> None:
		"""Initialize the menu.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.postcommand = options.pop('postcommand',None); options.pop('tearoff',None)
		super().__init__(master)
		self.items = []; self.revision = 0; self.traces = {}; self.batch = 0; self.batch_dirty = False; self.controller = session(self._root())

	def index(self,index: int | str) -> int | None:
		"""Index the menu.

		Parameters
		----------
		index : int | str
			Index identifying the requested item or source position.

		Returns
		-------
		int | None
			Result of the operation, or None when no value is available.
		"""
		if index in ('end','last'):return len(self.items)-1 if self.items else None
		if index=='active':return self.surface.active if self.surface is not None else None
		if isinstance(index,int) or str(index).isdigit():
			value=int(index)
			if 0<=value<len(self.items):return value
		for i,item in enumerate(self.items):
			if item.get('label')==index:return i
		raise tk.TclError(f'Unknown menu item: {index}')

	def type(self,index: int) -> str:
		"""Return the type for the menu.

		Parameters
		----------
		index : int
			Index identifying the requested item or source position.

		Returns
		-------
		str
			The type for the menu.
		"""
		return self.items[self.index(index)]['type']
	def entrycget(self,index: int | str,option: str) -> str:
		"""Return the entrycget for the menu.

		Parameters
		----------
		index : int | str
			Index identifying the requested item or source position.
		option : str
			Option used by this operation.

		Returns
		-------
		str
			The entrycget for the menu.
		"""
		value=self.items[self.index(index)].get(option,'')
		return str(value)

	def entryconfigure(self,index: int | str,**options: Any) -> None:
		"""Update a menu entry and refresh the affected popup presentation.

		Parameters
		----------
		index : int | str
			Index identifying the requested item or source position.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		i=self.index(index);item=self.items[i]
		if all(item.get(key)==value for key,value in options.items()):return
		item.update(options)
		if 'variable' in options:self.watch(i)
		self.changed()
	entryconfig=entryconfigure

	def add(self,kind: str,**options: Any) -> None:
		"""Add the menu.

		Parameters
		----------
		kind : str
			Category identifying the source construct or requested operation.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		label=options.pop('label','');underline=options.pop('underline',None)
		if '&' in label and underline is None:underline=label.index('&');label=label.replace('&','',1)
		item=dict(type=kind,label=label,state='normal',accelerator='',underline=underline)
		item.update(options)
		if kind=='cascade':
			sub=item.get('menu')
			if not isinstance(sub,Menu):raise ValueError('Submenus must be Menu objects.')
			pending=[sub];seen=set()
			while pending:
				candidate=pending.pop()
				if candidate is self:raise ValueError('A menu cannot contain itself.')
				if candidate in seen:continue
				seen.add(candidate);pending.extend(entry['menu'] for entry in candidate.items if entry['type']=='cascade')
		if kind=='checkbutton' and 'variable' not in item:item['variable']=tk.BooleanVar(self,value=False)
		if kind=='radiobutton' and 'variable' not in item:raise ValueError('Radio items need a shared variable.')
		self.items.append(item);self.watch(len(self.items)-1);self.changed()

	def export_item(self, item: dict[str,Any]) -> dict[str,Any]:
		"""Export the same action artwork for a desktop global menu.

		Parameters
		----------
		item : dict of str to object
			Live item model owned by this menu.

		Returns
		-------
		dict of str to object
			Copy with immutable PNG data, without passing Tk images to a worker.
		"""
		return dict(item,icon_data=icon_png(item.get('icon_label',item['label']))) if item['type']!='separator' else item

	def delete(self,first: int,last: str | None=None) -> None:
		"""Delete the menu.

		Parameters
		----------
		first : int
			First value or interval in the operation.
		last : str | None, optional
			Last value or interval in the operation.
		"""
		start=self.index(first);end=self.index(last) if last is not None else start
		if start is None or end is None:return
		for variable,trace in self.traces.values():variable.trace_remove('write',trace)
		self.traces.clear();del self.items[start:end+1]
		for i in range(len(self.items)):self.watch(i)
		self.changed()

	def add_command(self,**options: Any) -> None:
		"""Add the command.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.add('command',**options)
	def add_cascade(self,**options: Any) -> None:
		"""Add the cascade.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.add('cascade',**options)
	def add_checkbutton(self,**options: Any) -> None:
		"""Add the checkbutton.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.add('checkbutton',**options)
	def add_radiobutton(self,**options: Any) -> None:
		"""Add the radiobutton.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.add('radiobutton',**options)
	def add_separator(self) -> None:
		"""Add the separator."""
		self.add('separator')

	def watch(self,i: int) -> None:
		"""Watch the menu.

		Parameters
		----------
		i : int
			Index of the current item or source character.
		"""
		old=self.traces.pop(i,None)
		if old:
			try:old[0].trace_remove('write',old[1])
			except tk.TclError:pass
		variable=self.items[i].get('variable')
		if variable is not None:self.traces[i]=(variable,variable.trace_add('write',lambda *args:self.changed()))

	@contextmanager
	def batch_update(self) -> Iterator[Menu]:
		"""Return the batch update for the menu.

		Yields
		------
		Menu
			The batch update for the menu.
		"""
		self.batch+=1
		try:yield self
		finally:
			self.batch-=1
			if not self.batch and self.batch_dirty:
				self.batch_dirty=False;self.changed()

	def changed(self) -> None:
		"""Propagate menu changes to dependent state and views."""
		self.revision+=1
		if self.batch:self.batch_dirty=True
		else:self.controller.refresh(self)

	def invoke(self,index: int | str) -> None:
		"""Invoke the menu.

		Parameters
		----------
		index : int | str
			Index identifying the requested item or source position.
		"""
		item=self.items[self.index(index)]
		if item['state']=='disabled' or item['type']=='separator':return
		if item['type']=='checkbutton':
			variable=item['variable'];on=item.get('onvalue',1);off=item.get('offvalue',0)
			variable.set(off if (variable.get()==on or str(variable.get())==str(on)) else on)
		elif item['type']=='radiobutton':item['variable'].set(item.get('value',''))
		command=item.get('command')
		if command is not None:command()

	@property
	def surface(self) -> Popup | None:
		"""Return the surface for the menu.

		Returns
		-------
		Popup | None
			The surface for the menu.
		"""
		return next((surface for surface in self.controller.windows if surface.menu is self),None)
	def tk_popup(self,x: int,y: int,entry: int | str | None=None) -> str:
		"""Return the Tk popup for the menu.

		Parameters
		----------
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.
		entry : int | str | None, optional
			Entry used by this operation.

		Returns
		-------
		str
			The Tk popup for the menu.
		"""
		self.controller.open(self,int(x),int(y))
		if entry is not None and self.surface:self.surface.activate(self.index(entry))
		return 'break'
	post=tk_popup
	def unpost(self) -> None:
		"""Close the posted menu and release its active menu session."""
		self.controller.close()
	def grab_release(self) -> None:
		"""Release the active menu grab."""
		self.controller.close()
	def winfo_ismapped(self) -> int:
		"""Return the winfo ismapped for the menu.

		Returns
		-------
		int
			The winfo ismapped for the menu.
		"""
		return bool(self.surface and self.surface.visible)
	def winfo_rootx(self) -> int:
		"""Return the winfo rootx for the menu.

		Returns
		-------
		int
			The winfo rootx for the menu.
		"""
		return self.surface.winfo_rootx() if self.surface else super().winfo_rootx()
	def winfo_rooty(self) -> int:
		"""Return the winfo rooty for the menu.

		Returns
		-------
		int
			The winfo rooty for the menu.
		"""
		return self.surface.winfo_rooty() if self.surface else super().winfo_rooty()
	def winfo_width(self) -> int:
		"""Return the winfo width for the menu.

		Returns
		-------
		int
			The winfo width for the menu.
		"""
		return self.surface.winfo_width() if self.surface else super().winfo_width()
	def winfo_height(self) -> int:
		"""Return the winfo height for the menu.

		Returns
		-------
		int
			The winfo height for the menu.
		"""
		return self.surface.winfo_height() if self.surface else super().winfo_height()
	def yposition(self,index: int) -> int:
		"""Return the yposition for the menu.

		Parameters
		----------
		index : int
			Index identifying the requested item or source position.

		Returns
		-------
		int
			The yposition for the menu.
		"""
		return self.surface.rows[self.index(index)]['top']+2 if self.surface else 0
	def event_generate(self,sequence: str,**options: Any) -> None:
		"""Forward a generated event to the active menu popup.

		Parameters
		----------
		sequence : str
			Ordered values or key sequence to inspect.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		if self.surface and self.surface.visible:return self.surface.canvas.event_generate(sequence,**options)
		return super().event_generate(sequence,**options)

	def destroy(self) -> None:
		"""Destroy the menu and release its resources."""
		self.controller.forget(self)
		for variable,trace in self.traces.values():
			try:variable.trace_remove('write',trace)
			except tk.TclError:pass
		self.traces.clear();self.items.clear()
		super().destroy()


class Popup(tk.Toplevel):
	shortcut_context='menu'
	def __init__(self,controller: MenuSession,depth: int) -> None:
		"""Initialize the popup.

		Parameters
		----------
		controller : MenuSession
			Controller used by this operation.
		depth : int
			Current nesting level in the parsed source or widget hierarchy.
		"""
		super().__init__(controller.root);self.withdraw();self.overrideredirect(True)
		self.controller = controller; self.depth = depth; self.menu = None; self.rows = []
		self.active = None; self.visible = False; self.render_key = None; self.render_count = 0; self.geometry_key = None
		self.canvas = tk.Canvas(self,highlightthickness=0,borderwidth=0,takefocus=True)
		self.canvas.pack(fill='both',expand=True)
		self.face=self.small=None;self.font_key=None;self.widths=OrderedDict()
		for widget in (self,self.canvas):
			widget.bind('<Motion>',controller.motion)
			widget.bind('<ButtonPress-1>',controller.press)
			widget.bind('<ButtonRelease-1>',controller.release)
			widget.bind('<KeyPress>',controller.key)
			widget.bind('<Button-4>',lambda e:self.scroll(-1))
			widget.bind('<Button-5>',lambda e:self.scroll(1))
			widget.bind('<MouseWheel>',lambda e:self.scroll(-1 if e.delta>0 else 1))
		self.bind('<FocusOut>',controller.focus_out)

	def render(self,menu: Menu) -> bool:
		"""Render the popup.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		theme=appearance(self.controller.root)
		key=(menu,menu.revision,theme)
		if self.render_key==key:return False
		self.render_key=key;self.render_count+=1;self.menu=menu
		face,bg,fg,selected,selected_fg,disabled,border=theme
		self.theme = theme
		if self.font_key!=face:
			self.face=menu_font(self,face)
			self.small=menu_font(self,face);self.small.configure(size=max(7,abs(face[1])-1)*(-1 if face[1]<0 else 1))
			self.font_key=face;self.widths.clear()
		linespace=self.face.metrics('linespace');smallspace=self.small.metrics('linespace')
		self.canvas.configure(background=bg,yscrollincrement=max(20,linespace+8))
		self.configure(background=border)
		self.canvas.pack_configure(padx=1,pady=1)
		text_width=max([self.measure(item['label'],self.face) for item in menu.items]+[40])
		accel=max([self.measure(item.get('accelerator',''),self.face) for item in menu.items]+[0])
		descriptions=max([min(460,self.measure(item.get('description',''),self.small)) for item in menu.items]+[0])
		self.width = min(self.winfo_screenwidth()-12,max(120,text_width+accel+94,descriptions+82))
		self.canvas.delete('all');self.rows=[];self.icon_photos=[];y=2
		for i,item in enumerate(menu.items):
			if item['type']=='separator':
				self.canvas.create_line(10,y+4,self.width-10,y+4,fill=border);height=9
				self.rows.append(dict(top=y,height=height,rect=None,text=[]));y+=height;continue
			height=max(16,linespace)+8
			description=self.description(item.get('description',''),self.width-74)
			if description:height+=smallspace*(description.count('\n')+1)+3
			rect=self.canvas.create_rectangle(2,y,self.width-2,y+height,fill=bg,outline='')
			color=disabled if item['state']=='disabled' else fg
			text=[self.canvas.create_text(52,y+4,anchor='nw',text=self.elide(item['label'],max(30,self.width-accel-94),self.face),font=self.face,fill=color)]
			if item.get('accelerator'):text.append(self.canvas.create_text(self.width-24,y+4,anchor='ne',text=item['accelerator'],font=self.face,fill=color))
			if description:text.append(self.canvas.create_text(52,y+max(16,linespace)+8,anchor='nw',text=description,font=self.small,fill=color))
			if item['type']=='cascade':text.append(self.canvas.create_text(self.width-12,y+height/2,text='›',font=self.face,fill=color))
			if item['type'] in ('checkbutton','radiobutton'):
				value=item['variable'].get();checked=str(value)==str(item.get('value','')) if item['type']=='radiobutton' else (value==item.get('onvalue',1) or str(value)==str(item.get('onvalue',1)))
				if checked:
					if item['type']=='radiobutton':text.append(self.canvas.create_oval(12,y+height/2-3,18,y+height/2+3,fill=color,outline=''))
					else:text.append(self.canvas.create_line(8,y+height/2,13,y+height/2+5,22,y+height/2-5,fill=color,width=2))
			image=item.get('image') or menu_icon(self.controller.root,item.get('icon_label',item['label']))
			if image:
				self.icon_photos.append(image);self.canvas.create_image(38,y+height/2,image=image)
			self.rows.append(dict(top=y,height=height,rect=rect,text=text));y+=height
		self.total_height = y+2; self.height = min(y+2,max(80,self.winfo_screenheight()-30))
		self.canvas.configure(scrollregion=(0,0,self.width,self.total_height))
		self.canvas.yview_moveto(0);self.active=None
		return True

	def measure(self, text: str, face: font.Font) -> int:
		"""Measure the popup.

		Parameters
		----------
		text : str
			Text to inspect, display or transform.
		face : font.Font
			Face used by this operation.

		Returns
		-------
		int
			Integer result of the requested calculation or lookup.
		"""
		key=(str(face),text)
		if key in self.widths:
			self.widths.move_to_end(key);return self.widths[key]
		width=face.measure(text)
		if len(text)<=2048:
			self.widths[key]=width
			if len(self.widths)>512:self.widths.popitem(last=False)
		return width

	def elide(self, text: str,width: int,face: font.Font) -> str:
		"""Return the elide for the popup.

		Parameters
		----------
		text : str
			Text to inspect, display or transform.
		width : int
			Available or requested horizontal extent.
		face : font.Font
			Face used by this operation.

		Returns
		-------
		str
			The elide for the popup.
		"""
		if self.measure(text,face)<=width:return text
		first,last=0,len(text)
		while first<last:
			middle=(first+last+1)//2
			if self.measure(text[:middle]+'…',face)<=width:first=middle
			else:last=middle-1
		return text[:first]+'…'

	def description(self,text: str,width: int) -> str:
		"""Return the description for the popup.

		Parameters
		----------
		text : str
			Text to inspect, display or transform.
		width : int
			Available or requested horizontal extent.

		Returns
		-------
		str
			The description for the popup.
		"""
		lines=[];current=''
		for word in text.split():
			candidate=(current+' '+word).strip()
			if current and self.measure(candidate,self.small)>width:
				lines.append(self.elide(current,width,self.small));current=word
				if len(lines)==2:break
			else:current=candidate
		if current:lines.append(self.elide(current,width,self.small))
		return '\n'.join(lines[:3])

	def show(self,menu: Menu,x: int,y: int) -> None:
		"""Show the popup.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.
		"""
		self.render(menu)
		x=max(0,min(int(x),self.winfo_screenwidth()-self.width-2));y=max(0,min(int(y),self.winfo_screenheight()-self.height-2))
		geometry=f'{self.width+2}x{self.height+2}+{x}+{y}'
		if self.geometry_key!=geometry:self.geometry(geometry);self.geometry_key=geometry
		if not self.visible:self.deiconify();self.lift();self.visible=True

	def hide(self) -> None:
		"""Hide the popup."""
		if self.visible:self.withdraw();self.visible=False

	def row_at(self,x: int,y: float) -> int | None:
		"""Return the row at for the popup.

		Parameters
		----------
		x : int
			Horizontal position in the coordinate system of the operation.
		y : float
			Vertical position in the coordinate system of the operation.

		Returns
		-------
		int | None
			The row at for the popup.
		"""
		if not self.visible or not(self.winfo_rootx()<=x<self.winfo_rootx()+self.winfo_width() and self.winfo_rooty()<=y<self.winfo_rooty()+self.winfo_height()):return None
		y=self.canvas.canvasy(y-self.canvas.winfo_rooty())
		return next((i for i,row in enumerate(self.rows) if row['top']<=y<row['top']+row['height']),None)

	def activate(self,index: int | None,ensure: bool=False) -> None:
		"""Activate the popup.

		Parameters
		----------
		index : int | None
			Index identifying the requested item or source position.
		ensure : bool, optional
			Whether to enable ensure for this operation.
		"""
		if self.menu is None or self.theme is None:
			self.active=None;return
		limit=min(len(self.rows),len(self.menu.items))
		if index is not None and (not isinstance(index,int) or not 0<=index<limit):index=None
		if index is not None and (self.menu.items[index]['type']=='separator' or self.menu.items[index]['state']=='disabled'):index=None
		if self.active==index:return
		_,bg,fg,selected,selected_fg,disabled,_=self.theme
		for i,active in ((self.active,False),(index,True)):
			if i is None or not 0<=i<limit:continue
			row=self.rows[i];item=self.menu.items[i]
			if row['rect'] is None:continue
			self.canvas.itemconfigure(row['rect'],fill=selected if active else bg)
			for identity in row['text']:self.canvas.itemconfigure(identity,fill=selected_fg if active else disabled if item['state']=='disabled' else fg)
		self.active=index
		if ensure and index is not None:
			row=self.rows[index];top=self.canvas.canvasy(0)
			if row['top']<top:self.canvas.yview_moveto(row['top']/self.total_height)
			elif row['top']+row['height']>top+self.height:self.canvas.yview_moveto((row['top']+row['height']-self.height)/self.total_height)

	def scroll(self,direction: int) -> str:
		"""Scroll the popup.

		Parameters
		----------
		direction : int
			Direction of traversal, movement or replay.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.canvas.yview_scroll(direction*2,'units');return 'break'

	def destroy(self) -> None:
		"""Destroy the popup and release its resources."""
		self.face=self.small=None;self.widths.clear()
		super().destroy()


class MenuSession:
	def __init__(self,root: tyx.ui.app.Application) -> None:
		"""Initialize the menu session.

		Parameters
		----------
		root : tyx.ui.app.Application
			Root directory or owning application for this operation.
		"""
		self.root = root; self.windows = []; self.bar = None; self.owner = None; self.observers = set()
		self.hover_timer=self.theme_timer=self.focus_timer=None;self.pending = None; self.old_grab=self.old_focus='';self.old_status = 'local'
		self.prefix = ''; self.typed_at = 0; self.is_open = False; self.destroyed = False
		root.bind_all('<<ThemeChanged>>',self.theme_changed,add=True)

	def window(self,depth: int) -> Popup:
		"""Return the window for the menu session.

		Parameters
		----------
		depth : int
			Current nesting level in the parsed source or widget hierarchy.

		Returns
		-------
		Popup
			The window for the menu session.
		"""
		while len(self.windows)<=depth:self.windows.append(Popup(self,len(self.windows)))
		return self.windows[depth]

	def open(self,menu: Menu,x: int,y: int,bar: MenuBar|None=None,owner: ttk.Widget | None=None) -> None:
		"""Open the menu session.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.
		bar : MenuBar | None, optional
			Bar used by this operation.
		owner : ttk.Widget | None, optional
			Object whose resource use is registered or being updated.
		"""
		if self.destroyed:return
		if menu.postcommand:menu.postcommand()
		if not menu.winfo_exists() or not menu.items:return
		if not self.is_open:
			self.old_grab=str(self.root.tk.call('grab','current',self.root._w))
			if self.old_grab:self.old_status=str(self.root.tk.call('grab','status',self.old_grab))
			self.old_focus=str(self.root.tk.call('focus'))
		self.is_open=True;self.bar=bar;self.owner=owner
		self.prefix='';self.typed_at=0
		self.hide_after(0);window=self.window(0);mapped=window.visible;window.show(menu,x,y)
		if not mapped:
			window.update_idletasks()
			try:window.grab_set_global()
			except tk.TclError:window.grab_set()
			window.canvas.focus_set()
		if owner is not None:owner.state(['pressed'])

	def hide_after(self,depth: int) -> None:
		"""Hide the after.

		Parameters
		----------
		depth : int
			Current nesting level in the parsed source or widget hierarchy.
		"""
		self.cancel_hover()
		for window in self.windows[depth+1:]:window.hide()

	def close(self) -> None:
		"""Close the menu session and release its resources."""
		if not self.is_open:return
		self.is_open=False;self.cancel_hover()
		if self.focus_timer is not None:self.root.after_cancel(self.focus_timer);self.focus_timer=None
		for window in self.windows:window.hide()
		if self.windows:
			current=str(self.root.tk.call('grab','current',self.root._w))
			if current==self.windows[0]._w:self.windows[0].grab_release()
		if self.owner is not None and self.owner.winfo_exists():self.owner.state(['!pressed'])
		if self.bar is not None:self.bar.activate(None)
		self.bar=self.owner=None
		if not getattr(self.root,'_closing',False):
			if self.old_grab and self.root.tk.call('winfo','exists',self.old_grab):
				args=('grab','set','-global',self.old_grab) if self.old_status=='global' else ('grab','set',self.old_grab)
				self.root.tk.call(*args)
			if self.old_focus and self.root.tk.call('winfo','exists',self.old_focus):
				try:target=self.root.nametowidget(self.old_focus)
				except KeyError:target=None
				if not getattr(target,'_destroying',False):self.root.tk.call('focus',self.old_focus)
		self.old_grab=self.old_focus=''
		if not getattr(self.root,'_closing',False):self.root.event_generate('<<TyXMenuClosed>>',when='tail')

	def cancel_hover(self) -> None:
		"""Cancel the hover."""
		if self.hover_timer is not None:self.root.after_cancel(self.hover_timer);self.hover_timer=None
		self.pending=None

	def hit(self,x: int,y: int) -> tuple[Popup | None, int | None]:
		"""Return the hit for the menu session.

		Parameters
		----------
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.

		Returns
		-------
		tuple[Popup | None, int | None]
			The hit for the menu session.
		"""
		for window in reversed(self.windows):
			index=window.row_at(x,y)
			if index is not None:return window,index
		return None,None

	def motion(self,event: tk.Event|types.SimpleNamespace) -> str:
		"""Motion the menu session.

		Parameters
		----------
		event : tk.Event | types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if not self.is_open:return 'break'
		if self.bar is not None:
			index=self.bar.at_root(event.x_root,event.y_root)
			if index is not None:
				if self.bar.active!=index:self.bar.open(index)
				return 'break'
		window,index=self.hit(event.x_root,event.y_root)
		if window is None:self.cancel_hover()
		if window is not None:
			window.activate(index)
			item=window.menu.items[index]
			if item['type']=='cascade' and item['state']!='disabled':
				if any(w.visible and w.menu is item['menu'] for w in self.windows):return 'break'
				if self.pending!=(window,index):
					self.cancel_hover();self.pending=(window,index)
					self.hover_timer=self.root.after(180,lambda:self.cascade(window,index))
			else:self.hide_after(window.depth)
		return 'break'

	def cascade(self,window: Popup,index: int) -> None:
		"""Open the submenu associated with the current cascade item.

		Parameters
		----------
		window : Popup
			Window used by this operation.
		index : int
			Index identifying the requested item or source position.
		"""
		self.cancel_hover()
		if not self.is_open or not window.visible or window.active!=index or window.menu is None:return
		if not isinstance(index,int) or not 0<=index<len(window.menu.items):return
		parent=window.menu
		item=window.menu.items[index]
		if item['type']!='cascade' or item['state']=='disabled':return
		menu=item['menu']
		if menu.postcommand:menu.postcommand()
		# Post callbacks may close/rebuild the parent or destroy this submenu.
		if not self.is_open or not window.visible or window.menu is not parent:return
		if index>=len(parent.items) or parent.items[index] is not item or not menu.winfo_exists() or not menu.items:return
		self.hide_after(window.depth);child=self.window(window.depth+1)
		x=window.winfo_rootx()+window.winfo_width()-2
		child.render(menu)
		if x+child.width>child.winfo_screenwidth():x=window.winfo_rootx()-child.width
		y=window.canvas.winfo_rooty()+window.rows[index]['top']-window.canvas.canvasy(0)
		child.show(menu,x,y)

	def press(self,event: tk.Event) -> str:
		"""Press the menu session.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.bar is not None:
			index=self.bar.at_root(event.x_root,event.y_root)
			if index is not None:
				if index==self.bar.active:self.close()
				else:self.bar.open(index)
				return 'break'
		window,index=self.hit(event.x_root,event.y_root)
		if window is None:self.close()
		else:window.activate(index)
		return 'break'

	def release(self,event: tk.Event) -> str:
		"""Release the menu session.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if not self.is_open:return 'break'
		window,index=self.hit(event.x_root,event.y_root)
		if window is not None:
			window.activate(index)
			item=window.menu.items[index]
			if item['state']!='disabled' and item['type']!='separator':
				if item['type']=='cascade':self.cascade(window,index)
				else:self.perform(window,index)
		return 'break'

	def perform(self,window: Popup,index: int) -> None:
		"""Invoke the selected action and finish its popup session.

		Parameters
		----------
		window : Popup
			Window used by this operation.
		index : int
			Index identifying the requested item or source position.
		"""
		menu=window.menu
		if not menu.items[index].get('keepopen',False):self.close()
		menu.invoke(index)

	def key(self,event: tk.Event|types.SimpleNamespace) -> str:
		"""Return the key for the menu session.

		Parameters
		----------
		event : tk.Event | types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The key for the menu session.
		"""
		if not self.is_open:return 'break'
		window=next(w for w in reversed(self.windows) if w.visible)
		available=[i for i,item in enumerate(window.menu.items) if item['type']!='separator' and item['state']!='disabled']
		key=event.keysym
		if self.bar is not None and getattr(event,'state',0)&8 and len(key)==1:
			for i,item in enumerate(self.bar.items):
				label=item['label'];under=item.get('underline')
				letter=label[under] if under is not None and 0<=under<len(label) else next((char for char in label if char.isalpha()),'')
				if letter.casefold()==key.casefold():return self.bar.open(i)
		if key=='F10':self.close()
		elif key=='Escape':
			if window.depth:window.hide();self.cancel_hover()
			else:self.close()
		elif key in ('Down','Up','Home','End','Next','Prior') and available:
			if key in ('Home','End'):index=available[0 if key=='Home' else -1]
			else:
				delta=(1 if key in ('Down','Next') else -1)*(6 if key in ('Next','Prior') else 1)
				index=available[(available.index(window.active)+delta)%len(available)] if window.active in available else available[0 if delta>0 else -1]
			self.hide_after(window.depth);window.activate(index,True)
		elif key in ('Return','KP_Enter','space') and window.active is not None:
			item=window.menu.items[window.active]
			if item['type']=='cascade':self.cascade(window,window.active)
			else:self.perform(window,window.active)
		elif key=='Right':
			if window.active is not None and window.menu.items[window.active]['type']=='cascade':
				self.cascade(window,window.active);child=self.windows[window.depth+1]
				choices=[i for i,e in enumerate(child.menu.items) if e['type']!='separator' and e['state']!='disabled']
				if choices:child.activate(choices[0],True)
			elif self.bar is not None:self.bar.open((self.bar.active+1)%len(self.bar.items))
		elif key=='Left':
			if window.depth:window.hide();self.cancel_hover()
			elif self.bar is not None:self.bar.open((self.bar.active-1)%len(self.bar.items))
		elif event.char and event.char.isprintable():
			now=time.monotonic();self.prefix=(self.prefix if now-self.typed_at<.8 else '')+event.char.casefold();self.typed_at=now
			choices=[i for i in available if window.menu.items[i]['label'].casefold().startswith(self.prefix)]
			if not choices:
				self.prefix=event.char.casefold();choices=[i for i in available if window.menu.items[i]['label'].casefold().startswith(self.prefix)]
			if choices:window.activate(choices[0],True)
		return 'break'

	def focus_out(self,event: tk.Event) -> None:
		# Focus can move to a descendant submenu; check after Tk settles it.
		"""Focus the out.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.is_open and self.focus_timer is None:self.focus_timer=self.root.after_idle(self.check_focus)

	def check_focus(self) -> None:
		"""Check the focus."""
		self.focus_timer=None
		if self.is_open and not str(self.root.tk.call('focus')):self.close()

	def refresh(self,menu: Menu) -> None:
		"""Refresh the menu session from its current state.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.
		"""
		for observer in tuple(self.observers):observer(menu)
		if not menu.items and any(w.visible and w.menu is menu for w in self.windows):self.close();return
		for window in self.windows:
			if window.visible and window.menu is menu:
				active=window.active if window.active is None or window.active<len(menu.items) else None
				self.hide_after(window.depth);window.show(menu,window.winfo_rootx(),window.winfo_rooty());window.activate(active)

	def theme_changed(self,event: tk.Event | None=None) -> None:
		"""Handle changes to the theme.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.is_open and self.theme_timer is None:self.theme_timer=self.root.after_idle(self.repaint)

	def repaint(self) -> None:
		"""Refresh menu highlighting for the current pointer or key selection."""
		self.theme_timer=None
		for window in self.windows:
			if window.visible:
				active=window.active
				x,y=window.winfo_rootx(),window.winfo_rooty()
				if window.depth==0 and self.bar is not None:
					x,y=self.bar.popup_position(self.bar.active)
				window.show(window.menu,x,y);window.activate(active)

	def forget(self,menu: Menu) -> None:
		"""Remove a closed popup from the active menu session.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.
		"""
		if self.bar is menu or any(w.visible and w.menu is menu for w in self.windows):self.close()
		for window in self.windows:
			if window.menu is menu:window.menu=None;window.rows=[];window.render_key=None;window.canvas.delete('all')

	def destroy(self) -> None:
		"""Destroy the menu session and release its resources."""
		if self.destroyed:return
		self.close();self.destroyed=True
		if self.theme_timer is not None:self.root.after_cancel(self.theme_timer);self.theme_timer=None
		for window in self.windows:window.destroy()
		self.windows.clear()


class MenuBar(Menu):
	shortcut_context='menu'
	def __init__(self,master: tyx.ui.app.Application) -> None:
		"""Initialize the menu bar.

		Parameters
		----------
		master : tyx.ui.app.Application
			Parent Tk widget in the same Tcl interpreter.
		"""
		super().__init__(master);self.active = None; self.ranges = []; self.paint_key = None; self.alt_bindings = []
		self.canvas = tk.Canvas(self,highlightthickness=0,borderwidth=0,takefocus=True)
		self.canvas.pack(fill='both',expand=True)
		self.canvas.bind('<Configure>',lambda e:self.render())
		self.canvas.bind('<<ThemeChanged>>',lambda e:self.render())
		self.canvas.bind('<Motion>',self.motion_bar);self.canvas.bind('<Leave>',self.leave_bar)
		self.canvas.bind('<ButtonPress-1>',self.click_bar);self.canvas.bind('<KeyPress>',self.key_bar)
		self.face = None

	def changed(self) -> None:
		"""Propagate menu bar changes to dependent state and views."""
		self.revision+=1
		if self.batch:self.batch_dirty = True
		elif hasattr(self,'canvas'):
			self.render()
			for observer in tuple(self.controller.observers):observer(self)

	def add_cascade(self,**options: Any) -> None:
		"""Add the cascade.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		super().add_cascade(**options)
		index=len(self.items)-1;label=self.items[index]['label'];under=self.items[index].get('underline')
		letter=label[under] if under is not None and 0<=under<len(label) else next((char for char in label if char.isalpha()),'')
		if letter:
			sequence='<Alt-'+letter.lower()+'>'
			binding=self._root().bind(sequence,lambda e,i=index:self.open(i),add=True)
			self.alt_bindings.append((sequence,binding))

	def render(self) -> None:
		"""Render the menu bar."""
		theme=appearance(self._root());key=(self.revision,theme)
		if self.paint_key==key:return
		self.paint_key=key;face,bg,fg,selected,selected_fg,disabled,border=theme;self.theme = theme
		self.face=menu_font(self,face);height=self.face.metrics('linespace')+10
		self.canvas.configure(background=bg,height=height);self.configure(background=bg)
		self.canvas.delete('all');self.ranges=[];x=2
		for item in self.items:
			width=self.face.measure(item['label'])+22
			rect=self.canvas.create_rectangle(x,1,x+width,height-1,outline='',fill=bg)
			text=self.canvas.create_text(x+11,height/2,text=item['label'],font=self.face,anchor='w',fill=fg)
			self.ranges.append((x,x+width,rect,text));x+=width
		active=self.active;self.active=None;self.activate(active)

	def activate(self,index: int | None) -> None:
		"""Activate the menu bar.

		Parameters
		----------
		index : int | None
			Index identifying the requested item or source position.
		"""
		if self.active==index:return
		_,bg,fg,selected,selected_fg,_,_=self.theme
		for i,active in ((self.active,False),(index,True)):
			if i is None or i>=len(self.ranges):continue
			_,_,rect,text=self.ranges[i]
			self.canvas.itemconfigure(rect,fill=selected if active else bg)
			self.canvas.itemconfigure(text,fill=selected_fg if active else fg)
		self.active=index

	def at_root(self,x: int,y: int) -> int | None:
		"""Return the at root for the menu bar.

		Parameters
		----------
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.

		Returns
		-------
		int | None
			The at root for the menu bar.
		"""
		if not self.canvas.winfo_ismapped() or not self.canvas.winfo_rooty()<=y<self.canvas.winfo_rooty()+self.canvas.winfo_height():return None
		x-=self.canvas.winfo_rootx()
		return next((i for i,(first,last,_,_) in enumerate(self.ranges) if first<=x<last),None)

	def popup_position(self,index: int) -> tuple[int, int]:
		"""Popup the position.

		Parameters
		----------
		index : int
			Index identifying the requested item or source position.

		Returns
		-------
		tuple[int, int]
			Collected values in the order and structure defined by this
			operation.
		"""
		anchor=self.canvas if self.winfo_ismapped() else self._root()
		return anchor.winfo_rootx()+self.ranges[index][0],anchor.winfo_rooty()+(self.canvas.winfo_height() if self.winfo_ismapped() else 0)

	def open(self,index: int) -> str:
		"""Open the menu bar.

		Parameters
		----------
		index : int
			Index identifying the requested item or source position.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.render()
		if self.items[index].get('state')=='disabled':return 'break'
		self.activate(index)
		x,y=self.popup_position(index)
		self.controller.open(self.items[index]['menu'],x,y,bar=self)
		return 'break'

	def motion_bar(self,event: tk.Event) -> None:
		"""Motion the bar.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		index=self.at_root(event.x_root,event.y_root)
		if self.controller.is_open and self.controller.bar is self:
			if index is not None and self.active!=index:self.open(index)
		else:self.activate(index)

	def leave_bar(self,event: tk.Event) -> None:
		"""Handle pointer departure from the menu bar.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if not self.controller.is_open:self.activate(None)

	def click_bar(self,event: tk.Event) -> str:
		"""Return the click bar for the menu bar.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The click bar for the menu bar.
		"""
		index=self.at_root(event.x_root,event.y_root)
		if index is not None:self.open(index)
		return 'break'

	def winfo_ismapped(self) -> int:
		"""Return the winfo ismapped for the menu bar.

		Returns
		-------
		int
			The winfo ismapped for the menu bar.
		"""
		return tk.Frame.winfo_ismapped(self)

	def focus_first(self) -> str:
		"""Focus the first.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.open(0)
		return 'break'

	def key_bar(self,event: tk.Event) -> str | None:
		"""Return the key bar for the menu bar.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The key bar for the menu bar.
		"""
		return self.controller.key(event)

	def destroy(self) -> None:
		"""Destroy the menu bar and release its resources."""
		for sequence,binding in self.alt_bindings:self._root().unbind(sequence,binding)
		self.alt_bindings.clear();self.face=None
		super().destroy()


class MenuButton(ttk.Button):
	"""A themed button which opens a custom popup without native Menu widgets.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	menu : Menu
		Menu model displayed by the themed button.
	**options : dict, optional
		Tk construction/configuration options forwarded to the underlying
		widget.
	"""
	def __init__(self,master: tk.Misc,*,menu: Menu,**options: Any) -> None:
		"""Initialize the menu button.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		menu : Menu
			Menu receiving the generated actions or state updates.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		self.menu = menu; options.pop('command',None)
		super().__init__(master,command=self.open,**options)
		self.bind('<Down>',lambda e:self.open())
	def open(self) -> str:
		"""Open the menu button.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.menu.controller.open(self.menu,self.winfo_rootx(),self.winfo_rooty()+self.winfo_height(),owner=self)
		return 'break'
