"""Movable edge, workspace and floating panels with draggable headers."""
from __future__ import annotations
from typing import TYPE_CHECKING
from collections.abc import Callable
from dataclasses import dataclass

if TYPE_CHECKING:
	import types
	import tyx.ui.app
	from tyx.ui.workspace.layout import Leaf, PanelLeaf


import tkinter as tk
from tkinter import ttk,font
from tyx.ui.menus import Menu, MenuButton


@dataclass(frozen=True)
class EdgeDrop:
	"""An insertion point along a conventional dock edge."""
	edge: str
	anchor: str | None = None
	before: bool = True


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
	def __init__(self, master: tk.Misc, panel: DockPanel | DeferredPanel, edge: str) -> None:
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
		self.drag_origin: tuple[int,int] | None=None
		self.dragged=False
		self.bind('<ButtonPress-1>',self.drag_start)
		self.bind('<B1-Motion>',self.drag_move)
		self.bind('<ButtonRelease-1>',self.drag_end)
		for key in ('<Return>','<space>'):self.bind(key,lambda e:self.activate())
		self.bind('<Enter>',lambda e:self.highlight(True))
		self.bind('<Leave>',lambda e:self.highlight(False))
		self.bind('<FocusIn>',lambda e:self.draw())
		self.bind('<FocusOut>',lambda e:self.draw())
		self.bind('<<ThemeChanged>>',lambda e:self.fit_interface())
		self.bind('<Button-3>',lambda e:self.panel.menu.tk_popup(e.x_root,e.y_root))
		self.draw()

	def drag_start(self,event: tk.Event) -> str:
		"""Delay toggling until release so a drag does not open a panel."""
		self.drag_origin=event.x_root,event.y_root
		self.dragged=False
		return 'break'

	def drag_move(self,event: tk.Event) -> str:
		"""Preview the insertion point without constructing hidden panels."""
		if self.drag_origin is None:return 'break'
		if not self.dragged:
			x,y=self.drag_origin
			self.dragged=abs(event.x_root-x)+abs(event.y_root-y)>=5
		if self.dragged:
			host=self.panel.host
			target=host.edge_drop_target(self.panel.name,event.x_root,event.y_root)
			host.describe_edge_drop(self.panel.title,target)
		return 'break'

	def drag_end(self,event: tk.Event) -> str:
		"""Toggle on a click, or reorder on a completed drag."""
		if self.drag_origin is None:return 'break'
		x,y=self.drag_origin
		dragged=self.dragged or abs(event.x_root-x)+abs(event.y_root-y)>=5
		self.drag_origin=None;self.dragged=False
		if not dragged:return self.activate()
		host=self.panel.host
		target=host.edge_drop_target(self.panel.name,event.x_root,event.y_root)
		if target is not None:host.apply_edge_drop(self.panel.name,target,from_tab=True)
		else:host.app.status.set('Panel order unchanged.')
		return 'break'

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
		selected=self.panel.position in (self.edge,'view')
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


class DeferredPanel:
	"""Keep a hidden panel's edge tab and saved placement without its widgets."""

	def __init__(self, host: DockHost, name: str, title: str, factory: Callable[[], DockPanel]) -> None:
		self.host,self.name,self.title,self.factory=host,name,title,factory
		self.position='hidden'
		self.floating=False
		self.last_edge=host.app.preferences.dock_edges[name]

	@property
	def title_font(self) -> font.Font:
		return self.host.edge_font

	@property
	def title_font_key(self) -> tuple | None:
		return self.host.edge_font_key

	def refresh_title_font(self) -> None:
		self.host.refresh_edge_font()

	@property
	def menu(self) -> Menu:
		return self.host.ensure_panel(self.name).menu

	def toggle(self) -> None:
		if self.name=='find_replace':self.host.app.show_find()
		else:self.host.app.show_panel(self.name)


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
		self.app=app
		self.panels: dict[str, DockPanel]={}
		self.edges: dict[str, ttk.Frame]={}
		self.initializing=False
		self.deferred: dict[str, DeferredPanel]={}
		self.edge_font=font.Font(self,font='TkDefaultFont')
		self.edge_font_key=None
		self.refresh_edge_font()
		self.sizes = app.preferences.dock_sizes.copy()
		self.order=app.preferences.dock_order.copy()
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

	def refresh_edge_font(self) -> None:
		"""Share one title font among unconstructed edge tabs."""
		face=ttk.Style(self).lookup('TLabel','font') or 'TkDefaultFont'
		options=font.Font(self,font=face).actual();options['weight']='bold'
		key=tuple(sorted(options.items()))
		if key!=self.edge_font_key:
			self.edge_font.configure(**options);self.edge_font_key=key

	def register_panel(self, name: str, title: str, factory: Callable[[], DockPanel]) -> None:
		"""Record a panel factory and construct it only if initially visible."""
		self.deferred[name]=DeferredPanel(self,name,title,factory)
		position=self.app.preferences.docks[name]
		if position not in ('hidden','view'):self.ensure_panel(name).dock(position,persist=False)

	def ensure_panel(self, name: str) -> DockPanel:
		"""Return a panel, constructing its widgets on the first request."""
		panel=self.panels.get(name)
		if panel is None:
			slot=self.deferred[name]
			panel=slot.factory()
			panel.last_edge=slot.last_edge
			del self.deferred[name]
			if name=='archive' and hasattr(self.app,'file_drops'):
				self.app.file_drops.register_archive(panel)
			self.refresh_edges()
		return panel

	def entries(self) -> dict[str, DockPanel | DeferredPanel]:
		"""Include unconstructed panels when displaying or saving the layout."""
		return {**self.deferred, **self.panels}

	def toggle_panel(self, name: str) -> None:
		"""Toggle the requested panel without creating unrelated panels."""
		self.entries()[name].toggle()

	def set_position(self, name: str, position: str, *, persist: bool=True) -> None:
		"""Apply a position without building a panel that will stay hidden."""
		panel=self.panels.get(name)
		if panel is not None or position!='hidden':
			(panel or self.ensure_panel(name)).dock(position,persist=persist)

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

	def drop_target(self,x: int,y: int) -> tuple[str, Leaf | PanelLeaf | None,str]:
		"""Prefer workspace panes except in the outer window-edge drop zone."""
		edge=self.nearest_edge(x,y)
		if edge=='floating':return edge,None,''
		dx,dy=x-self.winfo_rootx(),y-self.winfo_rooty()
		if min(dx,dy,self.winfo_width()-dx,self.winfo_height()-dy)>24:
			target=self.app.workspace.panel_target(x,y)
			if target is not None:return 'view',target[0],target[1]
		return edge,None,''

	@staticmethod
	def contains(widget: tk.Misc,x: int,y: int) -> bool:
		"""Check whether screen coordinates fall within a mapped dock region."""
		if not widget.winfo_ismapped():return False
		dx,dy=x-widget.winfo_rootx(),y-widget.winfo_rooty()
		return 0<=dx<widget.winfo_width() and 0<=dy<widget.winfo_height()

	def edge_drop_target(self,name: str,x: int,y: int) -> EdgeDrop | None:
		"""Calculate an insertion point from mapped edge tabs or open panels."""
		for edge in self.edges:
			if self.contains(self.bars[edge],x,y):
				items={key:button for key,button in self.edge_buttons.items() if button.edge==edge}
			elif self.contains(self.edges[edge],x,y):
				items={key:panel for key,panel in self.panels.items() if panel.position==edge}
			else:continue
			vertical=edge in ('left','right')
			coordinate=y if vertical else x
			centers={}
			for key,widget in items.items():
				if not widget.winfo_ismapped():continue
				centers[key]=(widget.winfo_rooty()+widget.winfo_height()/2 if vertical else widget.winfo_rootx()+widget.winfo_width()/2)
			shown=sorted(centers,key=centers.get)
			others=[key for key in shown if key!=name]
			index=sum(centers[key]<=coordinate for key in others)
			# A drop at the same visible position must not change the relative
			# order of collapsed panels between two open ones.
			if name in shown and shown.index(name)==index:return EdgeDrop(edge)
			if index<len(others):return EdgeDrop(edge,others[index])
			if others:return EdgeDrop(edge,others[-1],False)
			return EdgeDrop(edge)
		return None

	def describe_edge_drop(self,title: str,target: EdgeDrop | None) -> None:
		"""Report a proposed order without changing geometry during the drag."""
		if target is None:description='drop on a dock edge'
		elif target.anchor is None:description=target.edge
		else:
			relative='before' if target.before else 'after'
			description=f'{target.edge}, {relative} {self.entries()[target.anchor].title}'
		self.app.status.set(f'Place {title}: {description}')

	def apply_edge_drop(self,name: str,target: EdgeDrop,*,from_tab: bool=False) -> None:
		"""Apply an edge insertion, preserving hidden and workspace panel states."""
		entry=self.entries()[name]
		old_order=self.order.copy()
		old_edge,old_position=entry.last_edge,entry.position
		if target.anchor is not None and target.anchor!=name:
			self.order.remove(name)
			self.order.insert(self.order.index(target.anchor)+(not target.before),name)
		elif target.edge!=old_edge:
			self.order.remove(name);self.order.append(name)
		if from_tab and entry.position in ('hidden','view'):
			entry.last_edge=target.edge
			self.refresh_edges()
		elif entry.position!=target.edge:
			# A header drag can also dock a floating or workspace panel.
			entry.dock(target.edge,persist=False)
		elif self.order!=old_order:self.refresh_edges()
		if self.order!=old_order or entry.last_edge!=old_edge or entry.position!=old_position:
			self.app.save_docks()
		self.app.status.set(f'{entry.title}: {target.edge} dock.')

	@staticmethod
	def arrange_packed(parent: tk.Misc,items: list[tk.Misc]) -> None:
		"""Adjust pack order without unmapping or reconstructing the widgets."""
		if len(items)<2:return
		wanted=set(items)
		current=[widget for widget in parent.pack_slaves() if widget in wanted]
		if current==items:return
		# Position each item immediately before its successor, leaving the sash
		# and all existing pack options intact.
		for index in range(len(items)-2,-1,-1):
			items[index].pack_configure(before=items[index+1])

	def refresh_edges(self) -> None:
		"""Refresh the edge tabs and occupied regions once per layout change."""
		if self.initializing:return
		for name,panel in self.entries().items():
			button=self.edge_buttons.get(name)
			if button is not None and (button.edge!=panel.last_edge or panel.floating):
				button.destroy();del self.edge_buttons[name];button=None
			if not panel.floating:
				if button is None:
					button=EdgeButton(self.bars[panel.last_edge],panel,panel.last_edge)
					button.pack(side='top' if panel.last_edge in ('left','right') else 'left')
					self.edge_buttons[name]=button
				elif button.panel is not panel:
					button.panel=panel;button.layout_key=button.paint_key=None;button.draw()
				elif button.selected!=(panel.position in (panel.last_edge,'view')):button.draw()
		for edge, region in self.edges.items():
			panels=[self.panels[name] for name in self.order if name in self.panels and self.panels[name].position==edge]
			buttons=[self.edge_buttons[name] for name in self.order if name in self.edge_buttons and self.edge_buttons[name].edge==edge]
			self.arrange_packed(region,panels)
			self.arrange_packed(self.bars[edge],buttons)
			region.grid() if panels else region.grid_remove()
			self.bars[edge].grid() if buttons else self.bars[edge].grid_remove()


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
		header = self.header = ttk.Frame(self)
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
		menu.add_separator()
		for side in ('left','right','top','bottom'):
			menu.add_command(label=f'Dock in view ({side})',command=lambda s=side:self.dock('view',target=self.host.app.workspace.active,side=s))
		button = MenuButton(header, text='⋮', width=0, menu=menu)
		button.pack(side='right')
		ttk.Button(header,text='−',width=2,command=self.toggle).pack(side='right')
		self.swap_control: ttk.Button | None=None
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

	def dock(self, position: str, persist: bool=True, *, target: Leaf | PanelLeaf | None=None, side: str='right') -> None:
		"""Dock the dock panel.

		Parameters
		----------
		position : str
			Position at which the operation applies.
		persist : bool, optional
			Whether to save the changed values in user preferences.
		target : Leaf | PanelLeaf | None, optional
			Location to split when docking in the view workspace.
		side : str, optional
			Side of the target occupied by the panel.
		"""
		if position not in ('left','right','top','bottom','floating','hidden','view'):raise ValueError('Unknown panel position.')
		if position=='view':
			self.host.app.workspace.dock_panel(self,target,side,persist=persist)
			return
		if self.position=='view':self.host.app.workspace.remove_panel(self)
		was_hidden=self.prepare_position(position)
		self.finish_position(was_hidden,persist)

	def prepare_position(self,position: str) -> bool:
		"""Release the old geometry manager and prepare the new location."""
		if self.floating:
			self.remember_geometry()
			self.tk.call('wm','forget',self._w)
			self.floating = False
		self.pack_forget();self.place_forget()
		was_hidden=self.position=='hidden'
		self.position = position
		if position in self.host.edges:self.last_edge=position
		if position == 'floating':
			self.tk.call('wm','manage',self._w)
			self.tk.call('wm','title',self._w,self.title)
			self.tk.call('wm','transient',self._w,self.host.app._w)
			self.tk.call('wm','geometry',self._w,self.saved_floating_geometry or getattr(self,'floating_geometry','300x360'))
			self.tk.call('wm','protocol',self._w,'WM_DELETE_WINDOW',self.close_command)
			self.floating = True
		elif position in self.host.edges:
			self.pack(in_=self.host.edges[position], side='left' if position in ('top','bottom') else 'top', fill='both', expand=True)
		if position=='view':
			if self.swap_control is None:
				workspace=self.host.app.workspace
				self.swap_control=ttk.Button(self.header,image=workspace.swap_image,width=2,padding=1,command=lambda:workspace.swap_panel(self))
				from tyx.ui.toolbar import Tooltip
				Tooltip(self.swap_control,'Swap this panel with its paired view or split')
			self.swap_control.pack(side='right')
		elif self.swap_control is not None:self.swap_control.pack_forget()
		return was_hidden

	def finish_position(self,was_hidden: bool,persist: bool) -> None:
		"""Refresh edge controls and notify newly visible panels."""
		self.host.refresh_edges()
		if was_hidden and self.position!='hidden':self.revealed()
		if persist:
			self.host.app.save_docks()

	def revealed(self) -> None:
		"""Update content when a previously hidden panel becomes visible."""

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
		edge_target=self.host.edge_drop_target(self.name,event.x_root,event.y_root)
		if edge_target is not None:self.host.describe_edge_drop(self.title,edge_target)
		else:
			position,target,side=self.host.drop_target(event.x_root,event.y_root)
			if target is not None:
				label=target.panel.title if hasattr(target,'panel') else target.view.owner_doc.session.display_name
				position='keep current location' if getattr(target,'panel',None) is self else f'{side} of {label}'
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
			self.dragged=False
			edge_target=self.host.edge_drop_target(self.name,event.x_root,event.y_root)
			if edge_target is not None:
				self.host.apply_edge_drop(self.name,edge_target)
				return
			position,target,side=self.host.drop_target(event.x_root,event.y_root)
			self.dock(position,target=target,side=side)
			if self.floating:
				self.tk.call('wm','geometry',self._w,f'+{max(0,event.x_root-100)}+{max(0,event.y_root-12)}')
