"""One document tab strip above a movable, recursively split view workspace."""
from __future__ import annotations
from typing import Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	import types
	import tyx.ui.app
	import tyx.ui.workspace.view
	from tyx.ui.panels.docking import DockPanel


from dataclasses import dataclass
import tkinter as tk
import colorsys
from tkinter import ttk
from PIL import Image,ImageDraw,ImageTk
from tyx.ui.toolbar import Tooltip
from tyx.ui.icons import button_image
from tyx.ui.chrome_icons import static_photo
from tyx.ui.workspace.toolbar import ViewControlSlot, tint_toolbar
from tyx.settings.color_sequence import SEQUENCE, color_variants

COLORS=SEQUENCE


def identity_image(root: tyx.ui.app.Application,number: int) -> tuple[str, ImageTk.PhotoImage]:
	"""Return the identity image for the layout.

	Parameters
	----------
	root : tyx.ui.app.Application
		Root directory or owning application for this operation.
	number : int
		Number used by this operation.

	Returns
	-------
	tuple[str, ImageTk.PhotoImage]
		The identity image for the layout.
	"""
	color=COLORS[number%len(COLORS)];shape=(number//len(COLORS))%4
	if number>=len(COLORS)*4:
		color='#'+''.join(f'{round(channel*255):02x}' for channel in colorsys.hsv_to_rgb((number*.61803398875)%1,.75,.7))
	image=Image.new('RGBA',(64,64));draw=ImageDraw.Draw(image)
	if shape==0:draw.ellipse((8,8,56,56),fill=color)
	elif shape==1:draw.polygon([(32,5),(59,32),(32,59),(5,32)],fill=color)
	elif shape==2:draw.rectangle((10,10,54,54),fill=color)
	else:draw.polygon([(32,5),(59,56),(5,56)],fill=color)
	return color,ImageTk.PhotoImage(image.resize((14,14),Image.Resampling.LANCZOS),master=root)


def draw_workspace_icon(name: str) -> Image.Image:
	"""Rasterize the existing 14-pixel split or swap icon."""
	image=Image.new('RGBA',(64,64));draw=ImageDraw.Draw(image)
	if name in ('swap','swap_vertical'):
		draw.line((8,22,54,22),fill='#34576a',width=5);draw.polygon([(55,22),(43,12),(43,32)],fill='#34576a')
		draw.line((55,44,9,44),fill='#34576a',width=5);draw.polygon([(8,44),(20,34),(20,54)],fill='#34576a')
	else:
		draw.rectangle((8,9,56,55),outline='#34576a',width=5)
		if name=='vertical':draw.line((9,32,55,32),fill='#34576a',width=5)
		else:draw.line((32,10,32,54),fill='#34576a',width=5)
	image=image.resize((14,14),Image.Resampling.LANCZOS)
	return image.transpose(Image.Transpose.ROTATE_90) if name=='swap_vertical' else image


@dataclass(eq=False)
class Leaf:
	view: tyx.ui.workspace.view.DocumentTab
	parent: Split | None = None
	container: ttk.Frame | None = None


@dataclass(eq=False)
class PanelLeaf:
	"""One existing dock panel occupying a workspace location."""

	panel: DockPanel
	parent: Split | None = None
	container: ttk.Frame | None = None


@dataclass(eq=False)
class Split:
	first: Leaf | PanelLeaf | Split
	second: Leaf | PanelLeaf | Split
	orient: str
	parent: Split | None = None
	ratio: float = .5
	paned: ttk.PanedWindow | None = None


class ViewWorkspace(ttk.Frame):
	def __init__(self,parent: ttk.Frame,app: tyx.ui.app.Application) -> None:
		"""Initialize the view workspace.

		Parameters
		----------
		parent : ttk.Frame
			Parent widget or controller that owns the created resource.
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		self._restore_nodes: list[Split]=[]
		super().__init__(parent);self.app = app; self.tree = None; self.active = None; self.layout = None; self.layout_timer = None; self.closed = False
		self.swap_image=static_photo(app,'workspace','swap',draw_workspace_icon)
		self.swap_vertical_image: tk.PhotoImage | None=None
		self.split_images={name:static_photo(app,'workspace',name,draw_workspace_icon) for name in ('horizontal','vertical')}
		self._highlighted_view=None
		self.bind('<<ThemeChanged>>',self.highlight_active_toolbar,add=True)
		self.focus_binding = app.bind_all('<FocusIn>',self.focus_event,add=True)
		self.click_binding = app.bind_all('<ButtonPress-1>',self.click_event,add=True)

	def layout_leaves(self,node: Leaf | PanelLeaf | Split | None=None) -> Iterator[Leaf | PanelLeaf]:
		"""Traverse both document and panel locations in display order.

		Parameters
		----------
		node : Leaf | PanelLeaf | Split | None, optional
			Subtree to traverse; the whole workspace if omitted.

		Yields
		------
		Leaf | PanelLeaf
			Each occupied location in the split tree.
		"""
		node=self.tree if node is None else node
		if isinstance(node,(Leaf,PanelLeaf)):yield node
		elif node is not None:
			yield from self.layout_leaves(node.first);yield from self.layout_leaves(node.second)

	def leaves(self,node: Leaf | PanelLeaf | Split | None=None) -> Iterator[Leaf]:
		"""Return only document leaves, preserving the document-controller API."""
		return (leaf for leaf in self.layout_leaves(node) if isinstance(leaf,Leaf))

	def panel_leaf(self,panel: DockPanel) -> PanelLeaf | None:
		"""Locate the existing pane for a panel, if it has one."""
		return next((leaf for leaf in self.layout_leaves() if isinstance(leaf,PanelLeaf) and leaf.panel is panel),None)

	def panel_target(self,x: int,y: int) -> tuple[Leaf | PanelLeaf,str] | None:
		"""Identify a pane and its nearest side from screen coordinates."""
		for leaf in self.layout_leaves():
			frame=leaf.container
			if frame is None or not frame.winfo_ismapped():continue
			width,height=frame.winfo_width(),frame.winfo_height()
			dx,dy=x-frame.winfo_rootx(),y-frame.winfo_rooty()
			if 0<=dx<width and 0<=dy<height:
				distances={'left':dx/width,'right':1-dx/width,'top':dy/height,'bottom':1-dy/height}
				return leaf,min(distances,key=distances.get)
		return None

	def insert_split(self,leaf: Leaf | PanelLeaf,added: Leaf | PanelLeaf,side: str,ratio: float=.5) -> None:
		"""Split a location without replacing either of its contents."""
		if side not in ('left','right','top','bottom'):raise ValueError('Unknown split side.')
		parent=leaf.parent
		first,second=(added,leaf) if side in ('left','top') else (leaf,added)
		node=Split(first,second,'horizontal' if side in ('left','right') else 'vertical',parent,ratio)
		leaf.parent=added.parent=node
		if parent is None:self.tree=node
		elif parent.first is leaf:parent.first=node
		else:parent.second=node

	def dock_panel(self,panel: DockPanel,target: Leaf | PanelLeaf | None=None,side: str='right',*,persist: bool=True) -> None:
		"""Move a singleton panel into a split, preserving the active editor."""
		previous=self.panel_leaf(panel)
		if target is None:
			if previous is not None:return
			target=self.active
		if target is previous or target not in self.layout_leaves():return
		self.capture_sizes()
		if previous is not None:self.unlink_leaf(previous)
		was_hidden=panel.prepare_position('view')
		self.insert_split(target,PanelLeaf(panel),side,.3 if side in ('left','top') else .7)
		self.rebuild()
		panel.finish_position(was_hidden,persist)

	def remove_panel(self,panel: DockPanel) -> None:
		"""Remove only the panel's split; its widget and document views survive."""
		leaf=self.panel_leaf(panel)
		if leaf is None:return
		self.capture_sizes()
		panel.place_forget()
		self.unlink_leaf(leaf)
		self.rebuild()

	def swap_panel(self,panel: DockPanel) -> None:
		"""Exchange a panel location with its sibling location or split."""
		leaf=self.panel_leaf(panel)
		if leaf is not None:self.swap_leaf(leaf)

	def save_panel_layout(self,event: tk.Event | None=None) -> None:
		"""Persist panel arrangements on layout changes, not on a timer."""
		if any(isinstance(leaf,PanelLeaf) for leaf in self.layout_leaves()):
			self.app.save_docks()

	def panel_layout(self) -> dict[str,object]:
		"""Serialize split proportions and panel names, never document contents."""
		if not any(isinstance(leaf,PanelLeaf) for leaf in self.layout_leaves()):return {}
		self.capture_sizes()
		def encode(node: Leaf | PanelLeaf | Split) -> dict[str,object]:
			if isinstance(node,Leaf):return {'document':True}
			if isinstance(node,PanelLeaf):return {'panel':node.panel.name}
			return {'orient':node.orient,'ratio':node.ratio,'first':encode(node.first),'second':encode(node.second)}
		return encode(self.tree)

	def restore_panel_layout(self,layout: dict[str,object]) -> None:
		"""Restore topology, reusing all open document panes and existing panels."""
		if not layout:return
		documents=list(self.leaves())
		used={leaf.view for leaf in documents}
		shown=[]
		def decode(node: dict) -> Leaf | PanelLeaf | Split:
			if 'document' in node:
				if documents:leaf=documents.pop(0)
				else:
					view=self.acquire(self.active.view.owner_doc,used=used);used.add(view)
					leaf=Leaf(view)
				leaf.parent=None
				return leaf
			if 'panel' in node:
				panel=self.app.dock_host.ensure_panel(node['panel'])
				shown.append((panel,panel.prepare_position('view')))
				return PanelLeaf(panel)
			first,second=decode(node['first']),decode(node['second'])
			split=Split(first,second,node['orient'],ratio=node['ratio'])
			first.parent=second.parent=split
			return split
		self.tree=decode(layout)
		# An imported layout must not discard existing views or their drafts.
		if documents:
			last=list(self.leaves())[-1]
			for leaf in documents:
				self.insert_split(last,leaf,'right');last=leaf
		self.rebuild()
		for panel,was_hidden in shown:panel.finish_position(was_hidden,False)

	def start(self,view: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Start the view workspace.

		Parameters
		----------
		view : tyx.ui.workspace.view.DocumentTab
			View displaying the document or resource.
		"""
		self.tree=self.active=Leaf(view);self.rebuild()

	def decorate(self,view: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Decorate the view workspace.

		Parameters
		----------
		view : tyx.ui.workspace.view.DocumentTab
			View displaying the document or resource.
		"""
		owner=view.owner_doc;frame=view.view_frame
		frame.configure(highlightbackground=owner.identity_color,highlightcolor=owner.identity_color)
		frame.workspace_view=view
		header=view.view_header=ttk.Frame(frame);header.pack(side='top',fill='x')
		controls=ttk.Frame(header);controls.pack(side='right')
		view.identity_control=ttk.Label(controls,image=owner.identity_photo,padding=0);view.identity_control.pack(side='left',padx=(2,3))
		view.identity_tooltip=Tooltip(view.identity_control,'Document identity')
		view.split_horizontal_control=ttk.Button(controls,image=self.split_images['vertical'],width=2,padding=1,command=lambda:self.split_view(view,'vertical'))
		view.split_vertical_control=ttk.Button(controls,image=self.split_images['horizontal'],width=2,padding=1,command=lambda:self.split_view(view,'horizontal'))
		view.split_horizontal_control.pack(side='left');view.split_vertical_control.pack(side='left')
		Tooltip(view.split_horizontal_control,'Split this view horizontally (top / bottom)')
		Tooltip(view.split_vertical_control,'Split this view vertically (side by side)')
		view.swap_control=ttk.Button(controls,image=self.swap_image,width=2,padding=1,command=lambda:self.swap(view))
		view.close_control=ttk.Button(controls,image=button_image(self.app,'cancel'),width=2,padding=1,command=lambda:self.close_view(view))
		view.swap_control.pack(side='left');view.close_control.pack(side='left')
		Tooltip(view.swap_control,'Swap this view with its paired view or split')
		Tooltip(view.close_control,'Close this view; keep the document open')
		view.control_slot=ViewControlSlot(header);view.control_slot.pack(side='left',fill='x',expand=True)
		view.type_controls=view.control_slot.content
		for widget in (header,view.identity_control,view.split_horizontal_control,view.split_vertical_control,view.swap_control,view.close_control):
			widget.bind('<ButtonPress-1>',lambda event,v=view:self.focus(v),add=True)

	def focus_event(self,event: tk.Event|types.SimpleNamespace) -> None:
		"""Focus the event.

		Parameters
		----------
		event : tk.Event | types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closed or getattr(self.app,'_closing',False):return
		widget=event.widget
		while widget is not None and widget is not self.app:
			view=getattr(widget,'workspace_view',None)
			if view is not None:
				if view is not getattr(self.app,'active_view',None):self.focus(view)
				return
			widget=getattr(widget,'master',None)

	def click_event(self,event: tk.Event) -> None:
		"""Focus the workspace view selected by a pointer event.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		before=self.app.active_view
		self.focus_event(event)
		if before is self.app.active_view:return
		widget=event.widget;session=self.app.active_view
		while widget is not None and widget is not self.app:
			candidate=getattr(widget,'editor_session',None)
			if candidate is not None:session=candidate;break
			widget=getattr(widget,'master',None)
		self.app.last_session=session
		if not isinstance(event.widget,(tk.Text,tk.Entry,ttk.Entry)):
			session.focus_editor() if hasattr(session,'focus_editor') else session.editor.focus_set()

	def focus(self,view: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Focus the view workspace.

		Parameters
		----------
		view : tyx.ui.workspace.view.DocumentTab
			View displaying the document or resource.
		"""
		leaf=next((leaf for leaf in self.leaves() if leaf.view is view),None)
		if leaf is None:return
		self.active=leaf;self.app.activate_tab(view.owner_doc,view=view)

	def acquire(self,owner: tyx.ui.workspace.view.DocumentTab,*,used: set[tyx.ui.workspace.view.DocumentTab] | None=None) -> tyx.ui.workspace.view.DocumentTab:
		"""Return the acquire for the view workspace.

		Parameters
		----------
		owner : tyx.ui.workspace.view.DocumentTab
			Document session whose view is needed.
		used : set of DocumentTab, optional
			Views already assigned during layout restoration.

		Returns
		-------
		tyx.ui.workspace.view.DocumentTab
			An available or newly constructed document view.
		"""
		if used is None:used={leaf.view for leaf in self.leaves()}
		available=[view for view in owner.views if view not in used]
		view=next((view for view in available if view.draft is not None),available[0] if available else None)
		if view is None:
			from tyx.ui.workspace.view import DocumentTab
			from tyx.ui.workspace.factory import create_view
			view=create_view(self.app,owner.session);view.attach_view(self)
			view.editor.project()
			if owner.external_change is not None:self.app.set_external_change(owner,owner.external_change)
		return view

	def release(self,view: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Release the view workspace.

		Parameters
		----------
		view : tyx.ui.workspace.view.DocumentTab
			View displaying the document or resource.
		"""
		view.view_frame.place_forget()
		if view is not view.owner_doc and view.draft is None:
			view.session.remove_view(view);view.dispose_view()

	def show_document(self,owner: tyx.ui.workspace.view.DocumentTab) -> tyx.ui.workspace.view.DocumentTab:
		"""Show the document.

		Parameters
		----------
		owner : tyx.ui.workspace.view.DocumentTab
			Object whose resource use is registered or being updated.

		Returns
		-------
		tyx.ui.workspace.view.DocumentTab
			Value produced by the requested operation.
		"""
		if self.active.view.owner_doc is owner:return self.active.view
		previous=self.active.view;view=self.acquire(owner)
		self.active.view=view;self.release(previous);self.position_views()
		return view

	def split_view(self,view: tyx.ui.workspace.view.DocumentTab,orient: str) -> None:
		"""Split the button's own pane even when another pane currently has focus.

		Parameters
		----------
		view : DocumentView
			Pane that will be split, independent of the current keyboard focus.
		orient : {'horizontal', 'vertical'}
			Orientation of the new paned container.
		"""
		if not any(leaf.view is view for leaf in self.leaves()):return
		self.focus(view)
		self.split(orient)

	def split(self,orient: str) -> None:
		"""Split the view workspace.

		Parameters
		----------
		orient : str
			Orient used by this operation.
		"""
		leaf=self.active;owner=leaf.view.owner_doc
		if any(view.draft is not None for view in owner.views):
			self.app.status.set('Apply or cancel the inline edit before splitting this document.');return
		self.capture_sizes();other=self.acquire(owner)
		if other.source_mode.get()!=leaf.view.source_mode.get():other.source_mode.set(leaf.view.source_mode.get())
		other.editor.project(leaf.view.editor.source_offset('insert'))
		other.editor.yview_moveto(leaf.view.editor.yview()[0])
		added=Leaf(other)
		self.insert_split(leaf,added,'right' if orient=='horizontal' else 'bottom')
		self.active=added;self.rebuild();self.focus(other);other.focus_editor();self.save_panel_layout()

	def swap(self,view: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Swap the view workspace.

		Parameters
		----------
		view : tyx.ui.workspace.view.DocumentTab
			View displaying the document or resource.
		"""
		leaf=next((leaf for leaf in self.leaves() if leaf.view is view),None)
		if leaf is None or leaf.parent is None:return
		self.swap_leaf(leaf);self.focus(view);view.focus_editor()

	def swap_leaf(self,leaf: Leaf | PanelLeaf) -> None:
		"""Swap any non-root leaf with its sibling subtree."""
		if leaf.parent is None:return
		self.capture_sizes();parent=leaf.parent;parent.first,parent.second=parent.second,parent.first
		self.rebuild();self.save_panel_layout()

	def unlink_leaf(self,leaf: Leaf | PanelLeaf) -> None:
		"""Detach a leaf and collapse its split, retaining another active document.

		Parameters
		----------
		leaf : Leaf
			Workspace leaf containing the affected view.
		"""
		parent=leaf.parent;sibling=parent.second if parent.first is leaf else parent.first;grand=parent.parent
		sibling.parent=grand
		if grand is None:self.tree=sibling
		elif grand.first is parent:grand.first=sibling
		else:grand.second=sibling
		if self.active is leaf:self.active=next(self.leaves(sibling),None) or next(self.leaves())
		leaf.parent=None

	def remove_leaf(self,leaf: Leaf) -> None:
		"""Release a document pane while retaining at least one document pane."""
		self.unlink_leaf(leaf)
		self.release(leaf.view)

	def close_view(self,view: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Close the view.

		Parameters
		----------
		view : tyx.ui.workspace.view.DocumentTab
			View displaying the document or resource.
		"""
		leaf=next((leaf for leaf in self.leaves() if leaf.view is view),None)
		if leaf is None or sum(1 for _ in self.leaves())<=1:return
		from tyx.ui.editor.editing import ComponentController
		if not ComponentController.finish_draft(view):return
		self.capture_sizes();self.remove_leaf(leaf);self.rebuild();self.focus(self.active.view);self.active.view.focus_editor();self.save_panel_layout()

	def remove_document(self,owner: tyx.ui.workspace.view.DocumentTab,replacement: tyx.ui.workspace.view.DocumentTab) -> None:
		"""Remove the document.

		Parameters
		----------
		owner : tyx.ui.workspace.view.DocumentTab
			Object whose resource use is registered or being updated.
		replacement : tyx.ui.workspace.view.DocumentTab
			Text or edits that replace matching source content.
		"""
		self.capture_sizes()
		for leaf in list(self.leaves()):
			if leaf.view.owner_doc is not owner:continue
			if sum(1 for _ in self.leaves())>1:self.remove_leaf(leaf)
			else:
				previous=leaf.view;leaf.view=self.acquire(replacement);self.release(previous)
		self.rebuild();self.save_panel_layout()

	def capture_sizes(self,node: Leaf | PanelLeaf | Split | None=None) -> None:
		"""Capture the sizes.

		Parameters
		----------
		node : Leaf | None, optional
			Parsed syntax node to inspect or translate.
		"""
		node=self.tree if node is None else node
		if not isinstance(node,Split) or node in self._restore_nodes:return
		if node.paned is not None and node.paned.winfo_exists():
			size=node.paned.winfo_width() if node.orient=='horizontal' else node.paned.winfo_height()
			if size>5:node.ratio=max(0.0,min(1.0,node.paned.sashpos(0)/size))
		self.capture_sizes(node.first);self.capture_sizes(node.second)

	def rebuild(self) -> None:
		"""Rebuild the view workspace from its current model state."""
		if self.layout_timer is not None:self.after_cancel(self.layout_timer);self.layout_timer=None
		for tab in self.app.tabs:
			for view in tab.views:view.view_frame.place_forget()
		for panel in self.app.dock_host.panels.values():
			if panel.position=='view':panel.place_forget()
		if self.layout is not None:self.layout.destroy()
		self.layout=ttk.Frame(self);self.layout.pack(fill='both',expand=True)
		def build(node: Leaf | PanelLeaf | Split,parent: ttk.Misc) -> ttk.Frame:
			"""Build the rebuild.

			Parameters
			----------
			node : Leaf
				Parsed syntax node to inspect or translate.
			parent : ttk.Misc
				Parent widget or controller that owns the created resource.

			Returns
			-------
			ttk.Frame
				Value produced by the requested operation.
			"""
			if isinstance(node,(Leaf,PanelLeaf)):node.container=ttk.Frame(parent);return node.container
			node.paned=ttk.PanedWindow(parent,orient=node.orient)
			node.paned.bind('<Configure>',self.queue_restore,add=True)
			node.paned.bind('<ButtonRelease-1>',self.save_panel_layout,add=True)
			node.paned.add(build(node.first,node.paned),weight=1);node.paned.add(build(node.second,node.paned),weight=1)
			return node.paned
		build(self.tree,self.layout).pack(fill='both',expand=True)
		self.position_views()
		self._restore_nodes=[self.tree] if isinstance(self.tree,Split) else []
		self.queue_restore()

	def queue_restore(self, event: tk.Event | None=None) -> None:
		"""Wait for allocated pane geometry before restoring divider positions.

		Parameters
		----------
		event : tkinter.Event, optional
			Geometry notification from a newly constructed split container.
		"""
		if not self.closed and self._restore_nodes and self.layout_timer is None:
			self.layout_timer=self.after_idle(self.restore_sizes)

	def restore_sizes(self) -> None:
		"""Restore one tree level, letting Tk resize children before descending."""
		self.layout_timer=None
		waiting=[];children=[]
		for node in self._restore_nodes:
			size=node.paned.winfo_width() if node.orient=='horizontal' else node.paned.winfo_height()
			if size<=5:
				waiting.append(node);continue
			node.paned.sashpos(0,round(size*node.ratio))
			children.extend(child for child in (node.first,node.second) if isinstance(child,Split))
		self._restore_nodes=waiting+children
		if children:self.queue_restore()

	def highlight_active_toolbar(self, event: tk.Event | None=None) -> None:
		"""Follow the focused pane using its light document identity color.

		Parameters
		----------
		event : tkinter.Event, optional
			Theme notification requiring the active styles to be reapplied.
		"""
		if self.closed:return
		view=getattr(self.app,'active_view',None);previous=self._highlighted_view
		if previous is not None and previous is not view and previous.view_header.winfo_exists():
			tint_toolbar(previous.view_header,None)
		self._highlighted_view=view
		if view is not None and hasattr(view,'view_header') and view.view_header.winfo_exists():
			tint_toolbar(view.view_header,color_variants(view.identity_color)[1])

	def swap_image_for(self,leaf: Leaf | PanelLeaf) -> tk.PhotoImage:
		"""Use up/down arrows for stacked panes, left/right for side-by-side panes."""
		if leaf.parent is not None and leaf.parent.orient=='vertical':
			if self.swap_vertical_image is None:
				self.swap_vertical_image=static_photo(self.app,'workspace','swap_vertical',draw_workspace_icon)
			return self.swap_vertical_image
		return self.swap_image

	def position_views(self) -> None:
		"""Place document views within the current workspace split geometry."""
		documents=list(self.leaves());closable=len(documents)>1
		for leaf in documents:
			leaf.view.view_frame.place(in_=leaf.container,x=0,y=0,relwidth=1,relheight=1)
			leaf.view.view_frame.lift()
			state=['!disabled'] if leaf.parent is not None else ['disabled']
			leaf.view.close_control.state(['!disabled'] if closable else ['disabled']);leaf.view.swap_control.state(state)
			leaf.view.swap_control.configure(image=self.swap_image_for(leaf))
		for leaf in self.layout_leaves():
			if isinstance(leaf,PanelLeaf):
				leaf.panel.place(in_=leaf.container,x=0,y=0,relwidth=1,relheight=1)
				leaf.panel.lift()
				if leaf.panel.swap_control is not None:leaf.panel.swap_control.configure(image=self.swap_image_for(leaf))
		self.highlight_active_toolbar()

	def destroy(self) -> None:
		"""Destroy the view workspace and release its resources."""
		self.closed=True;self._restore_nodes.clear();self._highlighted_view=None
		if self.layout_timer is not None:self.after_cancel(self.layout_timer);self.layout_timer=None
		# bind_all cannot remove one callback by ID; remove only our Tcl command.
		self.app._unbind(('bind','all','<FocusIn>'),self.focus_binding)
		self.app._unbind(('bind','all','<ButtonPress-1>'),self.click_binding)
		super().destroy();self.swap_image=self.swap_vertical_image=None;self.split_images.clear()
