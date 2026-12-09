"""Movable edge panels with draggable headers, floating windows, and sashes."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import types
	import tyx.ui.app


import tkinter as tk
from tkinter import ttk,font
from tyx.ui.menus import Menu, MenuButton


class EdgeButton(tk.Canvas):
	"""Compact, keyboard-accessible panel tab using the active theme's colors.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	panel : DockPanel
		Docking panel represented by this edge button.
	edge : {'left', 'right', 'top', 'bottom'}
		Dock edge containing the panel tab.
	"""
	def __init__(self, master: tk.Misc, panel: DockPanel, edge: str) -> None:
		"""Initialize the edge button.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		panel : DockPanel
			Dockable panel to update or inspect.
		edge : str
			Dock edge used for placement.
		"""
		super().__init__(master, highlightthickness=0, borderwidth=0, takefocus=True, cursor='hand2')
		self.panel, self.edge, self.hover, self.selected = panel, edge, False, None
		self.style = ttk.Style(self)
		self.layout_key=self.paint_key=None
		self.create_rectangle(0,0,1,1,tags='surface',width=1)
		self.create_text(0,0,text=panel.title,tags='title',angle=90 if edge=='left' else 270 if edge=='right' else 0)
		self.bind('<Button-1>',lambda e:self.activate())
		for key in ('<Return>','<space>'):self.bind(key,lambda e:self.activate())
		self.bind('<Enter>',lambda e:self.highlight(True))
		self.bind('<Leave>',lambda e:self.highlight(False))
		self.bind('<FocusIn>',lambda e:self.draw())
		self.bind('<FocusOut>',lambda e:self.draw())
		self.bind('<<ThemeChanged>>',lambda e:self.fit_interface())
		self.bind('<Button-3>',lambda e:panel.menu.tk_popup(e.x_root,e.y_root))
		self.draw()

	def activate(self) -> str:
		"""Activate the edge button.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.panel.toggle()
		return 'break'

	def highlight(self,value: bool) -> None:
		"""Highlight the edge button.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		self.hover=value;self.draw()

	def draw(self) -> None:
		"""Draw the edge button using its current state and dimensions."""
		style=self.style
		face=self.panel.title_font
		layout_key=(self.panel.title_font_key,self.panel.title,self.edge)
		if layout_key!=self.layout_key:
			metrics=face
			length,thickness=metrics.measure(self.panel.title)+18,metrics.metrics('linespace')+10
			self.tab_size = (thickness,length) if self.edge in ('left','right') else (length,thickness)
			self.layout_key=layout_key
		width,height=self.tab_size
		selected=self.panel.position==self.edge
		background=(style.lookup('TNotebook.Tab','background',('selected',)) if selected else '') or style.lookup('TFrame','background') or '#d9d9d9'
		foreground=style.lookup('TButton','foreground') or '#000000'
		border=style.lookup('TEntry','selectbackground') or '#3874b5'
		outline=border if selected or self.hover or self.focus_get() is self else background
		paint_key=(width,height,str(face),background,foreground,outline)
		self.selected=selected
		if paint_key==self.paint_key:return
		self.paint_key=paint_key
		self.configure(width=width,height=height,background=background)
		self.coords('surface',1,1,width-1,height-1)
		self.itemconfigure('surface',fill=background,outline=outline)
		self.coords('title',width/2,height/2)
		self.itemconfigure('title',font=face,fill=foreground)
		self.selected=selected

	def fit_interface(self) -> None:
		"""Fit the interface."""
		self.panel.refresh_title_font()
		self.layout_key=self.paint_key=None
		self.draw()


class DockHost(ttk.Frame):
	def __init__(self, master: tyx.ui.app.Application, app: tyx.ui.app.Application) -> None:
		"""Initialize the dock host.

		Parameters
		----------
		master : tyx.ui.app.Application
			Parent Tk widget in the same Tcl interpreter.
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		super().__init__(master)
		self.app, self.panels, self.edges = app, {}, {}
		self.sizes = app.preferences.dock_sizes.copy()
		self.save_timer = None
		self.rowconfigure(2, weight=1)
		self.columnconfigure(2, weight=1)
		self.center = ttk.Frame(self)
		self.center.grid(row=2, column=2, sticky="nsew")
		self.bars,self.edge_buttons={},{}
		for edge,row,column in (('left',1,0),('right',1,4),('top',0,0),('bottom',4,0)):
			bar=ttk.Frame(self)
			bar.grid(row=row,column=column,rowspan=3 if edge in ('left','right') else 1,columnspan=5 if edge in ('top','bottom') else 1,sticky='nsew')
			bar.grid_remove();self.bars[edge]=bar
		for edge, row, column in (("left",2,1), ("right",2,3), ("top",1,1), ("bottom",3,1)):
			region = ttk.Frame(self, width=self.sizes[edge] if edge in ('left','right') else 275, height=self.sizes[edge] if edge in ('top','bottom') else 190)
			region.pack_propagate(False)
			region.grid(row=row, column=column, columnspan=3 if edge in ('top','bottom') else 1, sticky="nsew")
			region.grid_remove()
			self.edges[edge] = region
			sash = ttk.Separator(region, orient='vertical' if edge in ('left','right') else 'horizontal', cursor='sb_h_double_arrow' if edge in ('left','right') else 'sb_v_double_arrow')
			sash.pack(side={'left':'right','right':'left','top':'bottom','bottom':'top'}[edge], fill='y' if edge in ('left','right') else 'x')
			sash.bind('<Button-1>', lambda e, name=edge: self.start_resize(e,name))
			sash.bind('<B1-Motion>', lambda e, name=edge: self.resize(e,name))
			sash.bind('<ButtonRelease-1>',lambda e:self.app.save_docks())

	def start_resize(self, event: types.SimpleNamespace, edge: str) -> None:
		"""Start the resize.

		Parameters
		----------
		event : types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		edge : str
			Dock edge used for placement.
		"""
		region = self.edges[edge]
		self.resize_start = event.x_root, event.y_root, region.winfo_width(), region.winfo_height()

	def resize(self, event: types.SimpleNamespace, edge: str) -> None:
		"""Resize the dock host.

		Parameters
		----------
		event : types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		edge : str
			Dock edge used for placement.
		"""
		x,y,width,height = self.resize_start
		if edge in ('left','right'):
			value = width + (event.x_root-x)*(1 if edge=='left' else -1)
			self.sizes[edge]=max(150,min(max(150,int(self.winfo_width()*.45)),value))
			self.edges[edge].configure(width=self.sizes[edge])
		else:
			value = height + (event.y_root-y)*(1 if edge=='top' else -1)
			self.sizes[edge]=max(110,min(max(110,int(self.winfo_height()*.45)),value))
			self.edges[edge].configure(height=self.sizes[edge])

	def queue_save(self) -> None:
		"""Queue the save."""
		if getattr(self.app,'_closing',False):return
		if self.save_timer is not None:self.after_cancel(self.save_timer)
		self.save_timer=self.after(300,self.finish_save)

	def finish_save(self) -> None:
		"""Finish the save."""
		self.save_timer=None
		if not getattr(self.app,'_closing',False):self.app.save_docks()

	def snapshot(self) -> tuple[dict[str, int], dict[str, str]]:
		"""Snapshot the dock host.

		Returns
		-------
		tuple[dict[str, int], dict[str, str]]
			Collected values in the order and structure defined by this
			operation.
		"""
		geometries=self.app.preferences.dock_geometry.copy()
		for name,panel in self.panels.items():
			if panel.floating:panel.remember_geometry()
			if getattr(panel,'saved_floating_geometry',None):geometries[name]=panel.saved_floating_geometry
		return self.sizes.copy(),geometries

	def destroy(self) -> None:
		"""Destroy the dock host and release its resources."""
		if self.save_timer is not None:self.after_cancel(self.save_timer);self.save_timer=None
		super().destroy()

	def nearest_edge(self, x: int, y: int) -> str:
		"""Return the nearest edge for the dock host.

		Parameters
		----------
		x : int
			Horizontal position in the coordinate system of the operation.
		y : int
			Vertical position in the coordinate system of the operation.

		Returns
		-------
		str
			The nearest edge for the dock host.
		"""
		x -= self.winfo_rootx(); y -= self.winfo_rooty()
		width, height = max(1,self.winfo_width()), max(1,self.winfo_height())
		if not (0 <= x <= width and 0 <= y <= height):
			return 'floating'
		distances = {'left':x/width,'right':(width-x)/width,'top':y/height,'bottom':(height-y)/height}
		return min(distances,key=distances.get)

	def refresh_edges(self) -> None:
		"""Refresh the edges."""
		for name,panel in self.panels.items():
			button=self.edge_buttons.get(name)
			if button is not None and (button.edge!=panel.last_edge or panel.floating):
				button.destroy();del self.edge_buttons[name];button=None
			if not panel.floating:
				if button is None:
					button=EdgeButton(self.bars[panel.last_edge],panel,panel.last_edge)
					button.pack(side='top' if panel.last_edge in ('left','right') else 'left')
					self.edge_buttons[name]=button
				elif button.selected!=(panel.position==panel.last_edge):button.draw()
		for edge, region in self.edges.items():
			region.grid() if any(panel.position==edge for panel in self.panels.values()) else region.grid_remove()
			self.bars[edge].grid() if any(button.edge==edge for button in self.edge_buttons.values()) else self.bars[edge].grid_remove()


class DockPanel(tk.Frame):
	shortcut_context = "panel"
	def __init__(self, host: DockHost, name: str, title: str) -> None:
		"""Initialize the dock panel.

		Parameters
		----------
		host : DockHost
			Host used by this operation.
		name : str
			Name of the requested item, field or resource.
		title : str
			Title shown for the dialog, document or navigation item.
		"""
		super().__init__(host, borderwidth=1, relief='solid')
		from tyx.ui.themes.surfaces import register_surface
		register_surface(self)
		self.host, self.name, self.title = host, name, title
		self.position, self.floating = 'hidden', False
		self.last_edge = host.app.preferences.dock_edges[name]
		self.saved_floating_geometry = host.app.preferences.dock_geometry.get(name)
		self.close_command = self.register(lambda:self.dock('hidden'))
		self.bind('<Configure>',self.geometry_changed,add=True)
		host.panels[name] = self
		header = ttk.Frame(self)
		header.pack(fill='x')
		self.title_font=font.Font(self,font='TkDefaultFont')
		self.title_font_key=None
		self.refresh_title_font()
		label = self.title_label = ttk.Label(header, text=title, cursor='fleur',font=self.title_font)
		label.bind('<<ThemeChanged>>',self.refresh_title_font,add=True)
		label.pack(side='left', fill='x', expand=True, padx=4)
		menu = self.menu = Menu(self, tearoff=False)
		for position in ('left','right','top','bottom','floating','hidden'):
			menu.add_command(label=('Float' if position=='floating' else 'Hide' if position=='hidden' else 'Dock '+position.title()), command=lambda p=position: self.dock(p))
		button = MenuButton(header, text='⋮', width=0, menu=menu)
		button.pack(side='right')
		ttk.Button(header,text='−',width=2,command=self.toggle).pack(side='right')
		for widget in (header,label):
			widget.bind('<Button-1>', self.drag_start)
			widget.bind('<B1-Motion>', self.drag_move)
			widget.bind('<ButtonRelease-1>', self.drag_end)
			widget.bind('<Button-3>', lambda e: menu.tk_popup(e.x_root,e.y_root))
		self.content = ttk.Frame(self, padding=3)
		self.content.pack(fill='both', expand=True)

	def refresh_title_font(self, event: tk.Event | None=None) -> None:
		"""Refresh the title font.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		face=ttk.Style(self).lookup('TLabel','font') or 'TkDefaultFont'
		options=font.Font(self,font=face).actual();options['weight']='bold'
		key=tuple(sorted(options.items()))
		if key!=self.title_font_key:
			self.title_font.configure(**options);self.title_font_key=key

	def dock(self, position: str, persist: bool=True) -> None:
		"""Dock the dock panel.

		Parameters
		----------
		position : str
			Position at which the operation applies.
		persist : bool, optional
			Whether to save the changed values in user preferences.
		"""
		if position not in ('left','right','top','bottom','floating','hidden'):raise ValueError('Unknown panel position.')
		if self.floating:
			self.remember_geometry()
			self.tk.call('wm','forget',self._w)
			self.floating = False
		self.pack_forget()
		self.position = position
		if position in self.host.edges:self.last_edge=position
		if position == 'floating':
			self.tk.call('wm','manage',self._w)
			self.tk.call('wm','title',self._w,self.title)
			self.tk.call('wm','transient',self._w,self.host.app._w)
			self.tk.call('wm','geometry',self._w,self.saved_floating_geometry or getattr(self,'floating_geometry','300x360'))
			self.tk.call('wm','protocol',self._w,'WM_DELETE_WINDOW',self.close_command)
			self.floating = True
		elif position != 'hidden':
			self.pack(in_=self.host.edges[position], side='left' if position in ('top','bottom') else 'top', fill='both', expand=True)
		self.host.refresh_edges()
		if persist:
			self.host.app.save_docks()

	def toggle(self) -> None:
		"""Toggle the dock panel."""
		if self.position=='hidden':
			if self.name=='find_replace':self.host.app.show_find()
			else:self.host.app.show_panel(self.name)
		else:
			self.dock('hidden')
			self.host.app.editor.focus_set()

	def remember_geometry(self) -> None:
		"""Remember the geometry."""
		if self.floating and self.winfo_exists():
			geometry=str(self.tk.call('wm','geometry',self._w))
			# Ignore transient 1x1 dimensions before the WM has mapped the panel.
			from tyx.settings.docks import validate_geometries
			try:validate_geometries({self.name:geometry})
			except ValueError:return
			self.saved_floating_geometry=geometry

	def geometry_changed(self,event: tk.Event) -> None:
		"""Handle changes to the geometry.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget is self and self.floating and not getattr(self.host.app,'_closing',False):
			self.remember_geometry();self.host.queue_save()

	def drag_start(self, event: tk.Event) -> None:
		"""Start dragging the docked panel.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		self.drag_origin = event.x_root, event.y_root, self.winfo_rootx(), self.winfo_rooty()
		self.dragged = False

	def drag_move(self, event: tk.Event) -> None:
		"""Update dragging the docked panel.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if abs(event.x_root-self.drag_origin[0])+abs(event.y_root-self.drag_origin[1]) < 5:
			return
		self.dragged = True
		position = self.host.nearest_edge(event.x_root,event.y_root)
		self.host.app.status.set(f"Place {self.title}: {position}")
		if self.floating:
			x = self.drag_origin[2]+event.x_root-self.drag_origin[0]
			y = self.drag_origin[3]+event.y_root-self.drag_origin[1]
			self.tk.call('wm','geometry',self._w,f'+{max(0,x)}+{max(0,y)}')

	def drag_end(self, event: tk.Event) -> None:
		"""Finish dragging the docked panel.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.dragged:
			self.dock(self.host.nearest_edge(event.x_root,event.y_root))
			if self.floating:
				self.tk.call('wm','geometry',self._w,f'+{max(0,event.x_root-100)}+{max(0,event.y_root-12)}')
