"""Optional DBusMenu export for KDE's X11/XWayland application menu registrar.

Tk alone owns the live menu model. The bus thread sees immutable snapshots
and queues actions back to Tk; it never calls a widget or reads a Tk
variable. The local menu returns automatically when desktop service
availability is lost.
"""
from __future__ import annotations
from typing import Any, Callable, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from dbus_next import Message, Variant
	from dbus_next.service import ServiceInterface
	from tyx.ui.menus import Menu
	from tyx.ui.menus import MenuBar
	import asyncio
	import tkinter as tk
	import tyx.ui.app
	import tyx.ui.menus


import ctypes as c
import ctypes.util
import importlib.util
import os
import queue
import sys
import threading
from tyx.platform.dbus_signature import wire_signature


WireProperties = dict[str, tuple[str, object]]
MenuSnapshot = tuple[int, dict[int, tuple[WireProperties, list[int]]]]
NativeNode = tuple[dict[str, 'Variant'], list[int]]
NativeNodes = dict[int, NativeNode]


REGISTRAR='com.canonical.AppMenu.Registrar'
REGISTRAR_PATH='/com/canonical/AppMenu/Registrar'
MENU_PATH='/org/tyx/MenuBar'
INTERFACE='com.canonical.dbusmenu'
LAYOUT_SIGNATURE='(ia{sv}av)'
DEFAULTS={'type':('s','standard'),'label':('s',''),'enabled':('b',True),'visible':('b',True),'icon-name':('s',''),'icon-data':('ay',b''),'shortcut':('aas',[]),'toggle-type':('s',''),'toggle-state':('i',-1),'children-display':('s',''),'disposition':('s','normal'),'accessible-desc':('s','')}


def client_window(root: tk.Tk) -> int | None:
	"""Return Tk's X11 client wrapper, not its inner window or WM decoration.

	Parameters
	----------
	root : tkinter.Tk
		Application window whose native X11 wrapper is resolved.

	Returns
	-------
	int or None
		X11 client wrapper ID, or no ID when native lookup fails.
	"""
	library=ctypes.util.find_library('X11')
	if not library:return None
	x=c.CDLL(library);window=c.c_ulong;pointer=c.c_void_p
	x.XOpenDisplay.argtypes=[c.c_char_p];x.XOpenDisplay.restype=pointer
	x.XCloseDisplay.argtypes=[pointer]
	x.XQueryTree.argtypes=[pointer,window,c.POINTER(window),c.POINTER(window),c.POINTER(c.POINTER(window)),c.POINTER(c.c_uint)]
	x.XFree.argtypes=[pointer]
	display=x.XOpenDisplay(os.environ.get('DISPLAY','').encode())
	if not display:return None
	children=c.POINTER(window)();count=c.c_uint();parent=window();screen=window()
	try:
		if not x.XQueryTree(display,root.winfo_id(),c.byref(screen),c.byref(parent),c.byref(children),c.byref(count)):return None
		return parent.value if parent.value!=screen.value else root.winfo_id()
	finally:
		if children:x.XFree(children)
		x.XCloseDisplay(display)


def shortcut(value: str) -> list[list[str]]:
	"""Convert displayed shortcut labels to DBusMenu's array-of-key-sequences.

	Parameters
	----------
	value : str
		Displayed shortcut label, such as ``Ctrl+Shift+S``.

	Returns
	-------
	list of list of str
		DBusMenu shortcut representation using canonical modifier names.
	"""
	if not value:return []
	keys=value.split('+');aliases={'Ctrl':'Control','Win':'Super','Cmd':'Super','Esc':'Escape','Enter':'Return','Space':'space','PgUp':'Page_Up','PgDn':'Page_Down'}
	return [[aliases.get(key,key) for key in keys]]


def properties(item: dict[str, Any]) -> WireProperties:
	"""Return the properties for the global menu.

	Parameters
	----------
	item : dict[str, object]
		Individual value or widget item being processed.

	Returns
	-------
	WireProperties
		The properties for the global menu.
	"""
	if item['type']=='separator':return {'type':('s','separator'),'visible':('b',True)}
	label=item['label'].replace('_','__');under=item.get('underline')
	if under is not None and 0<=under<len(item['label']):
		position=len(item['label'][:under].replace('_','__'));label=label[:position]+'_'+label[position:]
	result: WireProperties = {'label':('s',label),'enabled':('b',item.get('state')!='disabled'),'visible':('b',True)}
	if item['type']=='cascade':result['children-display']=('s','submenu')
	if item.get('accelerator'):result['shortcut']=('aas',shortcut(item['accelerator']))
	if item['type'] in ('checkbutton','radiobutton'):
		value=item['variable'].get();on=item.get('value','') if item['type']=='radiobutton' else item.get('onvalue',1)
		result['toggle-type']=('s','radio' if item['type']=='radiobutton' else 'checkmark')
		result['toggle-state']=('i',int(value==on or str(value)==str(on)))
	icons={'new':'document-new','open':'document-open','save':'document-save','save as':'document-save-as','save all':'document-save-all','close tab':'tab-close','exit':'application-exit','undo':'edit-undo','redo':'edit-redo','cut':'edit-cut','copy':'edit-copy','paste':'edit-paste','select all':'edit-select-all','find and replace':'edit-find-replace','preferences':'configure','instructions':'help-contents','about':'help-about','build document':'system-run','stop build':'process-stop'}
	icon=item.get('icon_name') or icons.get(item['label'].casefold().rstrip(' .…'))
	data=item.get('icon_data')
	if isinstance(data,bytes):result['icon-data']=('ay',data)
	elif icon:result['icon-name']=('s',icon)
	return result


class EventQueue(queue.Queue):
	"""Wake the Tk notifier when the bus worker publishes a message."""
	def __init__(self, fd: int) -> None:
		super().__init__()
		self.fd = fd
		self.lock = threading.Lock()

	def put(self, item: Any, block: bool=True, timeout: float | None=None) -> None:
		super().put(item, block, timeout)
		with self.lock:
			if self.fd is not None:
				try:os.write(self.fd, b'x')
				except BlockingIOError:pass

	def close(self) -> None:
		with self.lock:
			if self.fd is not None:os.close(self.fd);self.fd=None


class GlobalMenu:
	"""Main-thread adapter with automatic local-menu fallback.

	Parameters
	----------
	root : tkinter.Tk
		Application interpreter owning the affected widgets.
	bar : MenuBar
		Application menu model mirrored by the global-menu adapter.
	"""
	def __init__(self,root: tk.Tk,bar: MenuBar) -> None:
		"""Initialize the global menu.

		Parameters
		----------
		root : tk.Tk
			Root directory or owning application for this operation.
		bar : MenuBar
			Bar used by this operation.
		"""
		self.root = root; self.bar = bar; self.transport = None; self.closed = False
		self.timer=self.pending=None;self.binding = None; self.targets = {}; self.identities = {}; self.next_id = 1
		self.revision = 0; self.snapshot = None; self.events = queue.Queue(); self.status = 'Local menus'
		self.observing = False; self.available = False
		self.recovery_timer = None; self.recovery_activate = False; self.action_depth = 0; self.global_open_count = 0
		if sys.platform!='linux' or not os.environ.get('DBUS_SESSION_BUS_ADDRESS') or not importlib.util.find_spec('dbus_next'):return
		if root.tk.call('tk','windowingsystem')!='x11':return
		self.observing=True;bar.controller.observers.add(self.changed)
		if not hasattr(root.tk,'createfilehandler'):
			bar.controller.observers.discard(self.changed);self.observing=False;return
		import tkinter as tk
		self.read_fd,write_fd=os.pipe2(os.O_NONBLOCK | os.O_CLOEXEC)
		self.events=EventQueue(write_fd)
		root.tk.createfilehandler(self.read_fd,tk.READABLE,self.readable)
		self.window_state=None;self.window_id=None;self.recovery_pending=False
		self.bindings={sequence:root.bind(sequence,self.lifecycle,add=True) for sequence in ('<Map>','<Unmap>','<Configure>','<FocusIn>','<Destroy>','<<TyXMenuClosed>>','<ButtonPress>')}
		self.pending=root.after_idle(self.start)

	def lifecycle(self,event: tk.Event) -> None:
		"""Resume deferred maintenance on relevant GUI lifecycle events."""
		if self.closed:return
		kind=str(event.type)
		if kind in ('Configure','22','Map','19','Unmap','18') and event.widget is not self.root:return
		if kind in ('Destroy','17') and event.widget is self.root:return
		if kind in ('Configure','22'):
			state=self.root.state()
			if state==self.window_state:return
			self.window_state=state
		if self.pending is None:
			self.pending=self.root.after_idle(self.maintain)

	def maintain(self) -> None:
		"""Reconcile registration after a window or menu lifecycle event."""
		self.pending=None
		if self.closed or not self.root.winfo_ismapped():return
		state=self.root.state()
		if state in ('iconic','withdrawn'):return
		self.window_state=state
		if self.transport is not None and not self.transport.thread.is_alive():
			self.transport.stop();self.transport=None;self.set_available(False)
		if self.transport is None:self.start();return
		self.flush()
		self.recover()

	def readable(self,fd: int,mask: int) -> None:
		"""Drain native wakeups and deliver queued messages on the Tk thread."""
		try:
			while os.read(fd,65536):pass
		except BlockingIOError:pass
		self.dispatch()

	def start(self) -> None:
		"""Start the global menu."""
		self.pending=None
		if self.closed or self.transport is not None or not self.root.winfo_ismapped():return
		try:window=client_window(self.root)
		except (OSError,AttributeError):window=None
		if not window:self.status='Local menus (no X11 client window)';return
		self.flush()
		self.transport=BusTransport(window,self.snapshot,self.events)
		self.window_id=window;self.transport.start()

	def request_recovery(self,activate: bool=False) -> None:
		"""Record a repair request without scheduling recurring checks."""
		if self.closed or not self.available:return
		self.recovery_pending=True
		self.recover()

	def recover(self) -> None:
		"""Repair only when no menu or modal dialog owns the interaction."""
		if self.closed or not self.available or not self.recovery_pending:return
		if not self.root.winfo_ismapped() or self.root.state() in ('iconic','withdrawn'):return
		if self.action_depth or self.root.grab_current() is not None or self.bar.controller.is_open or self.global_open_count:return
		self.recovery_pending=False
		if self.transport:self.transport.recover_registration(False)

	def set_available(self,available: bool) -> None:
		"""Set the available.

		Parameters
		----------
		available : bool
			Whether to enable available for this operation.
		"""
		if not available:self.global_open_count=0
		if self.available==available:return
		self.available=available
		self.arrange_bar()

	def arrange_bar(self) -> None:
		"""Arrange the local menu bar for the active desktop-menu state."""
		if self.closed or not self.bar.winfo_exists():return
		if self.available:
			if self.bar.controller.bar is self.bar:self.bar.controller.close()
			if self.bar.winfo_manager():self.bar.pack_forget()
		elif not self.bar.winfo_manager():
			children=self.root.pack_slaves()
			self.bar.pack(fill='x',before=children[0]) if children else self.bar.pack(fill='x')

	def set_menu(self,bar: tyx.ui.menus.MenuBar) -> None:
		"""Set the menu.

		Parameters
		----------
		bar : tyx.ui.menus.MenuBar
			Bar used by this operation.
		"""
		self.bar=bar
		self.arrange_bar()
		if self.observing:self.changed(bar)

	def changed(self,menu: Menu) -> None:
		"""Propagate global menu changes to dependent state and views.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.
		"""
		if self.closed or self.pending is not None:return
		# Context menus are deliberately local. Follow only application descendants.
		candidate=menu
		while candidate is not self.bar and candidate is not self.root:
			candidate=getattr(candidate,'master',self.root)
		if candidate is self.bar:self.pending=self.root.after_idle(self.flush)

	def flush(self) -> None:
		"""Emit the buffered global menu content in source order."""
		self.pending=None
		if self.closed or not self.bar.winfo_exists():return
		targets={};identities={};nodes={0:({},[])}
		def walk(menu: Menu,parent: int) -> None:
			"""Visit menu items while publishing their current exported state.

			Parameters
			----------
			menu : Menu
				Menu receiving the generated actions or state updates.
			parent : int
				Parent widget or controller that owns the created resource.
			"""
			for item in menu.items:
				identity=id(item);number=self.identities.get(identity)
				# Old target references prevent object-id reuse until this snapshot.
				if number is None:number=self.next_id;self.next_id+=1
				identities[identity]=number;targets[number]=(menu,item)
				export=getattr(menu,'export_item',None)
				nodes[number]=(properties(export(item) if export else item),[]);nodes[parent][1].append(number)
				if item['type']=='cascade':walk(item['menu'],number)
		walk(self.bar,0)
		self.targets=targets;self.identities=identities
		if self.snapshot is None or nodes!=self.snapshot[1]:
			self.revision=(self.revision+1)&0xffffffff;self.snapshot=(self.revision,nodes)
			if self.transport:self.transport.publish(self.snapshot)

	def dispatch(self) -> None:
		"""Dispatch the global menu."""
		if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
		if self.closed:return
		try:
			for _ in range(32):
				kind,value,future=self.events.get_nowait()
				if kind=='status':self.status=value;continue
				if kind=='availability':self.set_available(value);continue
				if kind=='recover':self.request_recovery(False);continue
				if kind=='menu-state':self.global_open_count=value;self.recover();continue
				target=self.targets.get(value)
				before=self.revision
				try:
					if kind=='prepare':
						menu=self.bar if value==0 else target[1].get('menu') if target else None
						if menu is not None and menu.winfo_exists() and menu.postcommand:menu.postcommand()
					elif kind=='click' and target:
						menu,item=target
						if menu.winfo_exists() and item in menu.items and item['type'] not in ('cascade','separator'):
							# A modal dialog must not receive actions intended for the main window.
							grab=self.root.grab_current();local=self.bar.controller
							if grab is None or (grab in local.windows and not local.old_grab):
								local.close()
								# The panel may still own focus. Route editor commands to the
								# last widget without changing native focus/active-window state.
								previous=getattr(self.root,'_menu_command_focus',None)
								self.root._menu_command_focus=self.root.focus_get() or self.root.focus_lastfor()
								self.action_depth+=1
								try:menu.invoke(menu.items.index(item))
								finally:
									self.action_depth-=1;self.root._menu_command_focus=previous
									self.recover()
				finally:
					if not self.closed:
						if self.pending is not None:self.root.after_cancel(self.pending);self.pending=None
						self.flush()
					if future is not None and self.transport:self.transport.answer(future,self.revision!=before)
		except queue.Empty:pass
		finally:
			if not self.closed and not self.events.empty():
				self.timer=self.root.after_idle(self.dispatch)

	def close(self) -> None:
		"""Close the global menu and release its resources."""
		if self.closed:return
		if not getattr(self.root,'_closing',False):self.set_available(False)
		self.closed=True
		if self.observing:self.bar.controller.observers.discard(self.changed)
		for sequence,binding in getattr(self,'bindings',{}).items():self.root.unbind(sequence,binding)
		if hasattr(self,'read_fd'):
			self.root.tk.deletefilehandler(self.read_fd)
			self.events.close();os.close(self.read_fd)
		for timer in (self.timer,self.pending,self.recovery_timer):
			if timer is not None:self.root.after_cancel(timer)
		self.timer=self.pending=self.recovery_timer=None
		if self.transport:self.transport.stop()
		self.targets.clear();self.identities.clear();self.snapshot=None


def make_interface(transport: BusTransport) -> ServiceInterface:
	"""Import the optional bindings only in the bus worker.

	Parameters
	----------
	transport : BusTransport
		Worker-owned DBus transport publishing menu state and events.

	Returns
	-------
	dbus_next.service.ServiceInterface
		Worker-owned DBusMenu service instance.
	"""
	from dbus_next import Variant,DBusError
	from dbus_next.service import ServiceInterface,method,dbus_property,signal
	from dbus_next.constants import PropertyAccess
	class DBusMenu(ServiceInterface):
		def __init__(self) -> None:
			"""Initialize the D-Bus menu."""
			super().__init__(INTERFACE);self.replace(transport.snapshot,False)

		def replace(self,snapshot: MenuSnapshot,notify: bool=True) -> None:
			"""Replace the D-Bus menu.

			Parameters
			----------
			snapshot : MenuSnapshot
				Captured immutable state to read, compare or restore.
			notify : bool, optional
				Whether to notify dependent views or listeners of the change.
			"""
			old=getattr(self,'nodes',{})
			self.revision,raw=snapshot
			self.nodes={i:({name:Variant(*value) for name,value in props.items()},children) for i,(props,children) in raw.items()}
			if not notify:return
			# Keep desktop QAction/QMenu identities alive for value-only changes.
			def structure(nodes: NativeNodes) -> dict[int, tuple[tuple[int, ...], tuple[Variant | None, ...]]]:
				"""Return the structure for the replace.

				Parameters
				----------
				nodes : NativeNodes
					Parsed syntax nodes in their original source order.

				Returns
				-------
				dict[int, tuple[tuple[int, ...], tuple[Variant | None, ...]]]
					The structure for the replace.
				"""
				return {i:(tuple(children),tuple(props.get(name) for name in ('type','toggle-type','children-display'))) for i,(props,children) in nodes.items()}
			if structure(old)!=structure(self.nodes):self.LayoutUpdated(self.revision,0)
			else:
				updated=[];removed=[]
				for i,(props,children) in self.nodes.items():
					before=old[i][0];changed={name:value for name,value in props.items() if before.get(name)!=value}
					missing=[name for name in before if name not in props]
					if changed:updated.append([i,changed])
					if missing:removed.append([i,missing])
				if updated or removed:self.ItemsPropertiesUpdated(updated,removed)

		def require(self,number: int) -> NativeNode:
			"""Return the require for the D-Bus menu.

			Parameters
			----------
			number : int
				Number used by this operation.

			Returns
			-------
			NativeNode
				The require for the D-Bus menu.
			"""
			if number not in self.nodes:raise DBusError(INTERFACE+'.Error.InvalidMenuItem',str(number))
			return self.nodes[number]

		def props(self,number: int,names: Iterable[str]) -> dict[str, Variant]:
			"""Return the props for the D-Bus menu.

			Parameters
			----------
			number : int
				Number used by this operation.
			names : Iterable[str]
				Names used by this operation.

			Returns
			-------
			dict[str, Variant]
				The props for the D-Bus menu.
			"""
			props=self.require(number)[0]
			return {k:v for k,v in props.items() if not names or k in names}

		def layout(self,number: int,depth: int,names: Iterable[str]) -> list[object]:
			"""Layout the D-Bus menu.

			Parameters
			----------
			number : int
				Number used by this operation.
			depth : int
				Current nesting level in the parsed source or widget hierarchy.
			names : Iterable[str]
				Names used by this operation.

			Returns
			-------
			list[object]
				Collected values in the order and structure defined by this
				operation.
			"""
			children=self.require(number)[1]
			return [number,self.props(number,names),[] if depth==0 else [Variant(LAYOUT_SIGNATURE,self.layout(i,depth-1,names)) for i in children]]

		@wire_signature(dbus_property(access=PropertyAccess.READ), output='u')
		def Version(self) -> int:
			"""Return the version for the D-Bus menu.

			Returns
			-------
			int
				The version for the D-Bus menu.
			"""
			return 4
		@wire_signature(dbus_property(access=PropertyAccess.READ), output='s')
		def TextDirection(self) -> str:
			"""Return the text direction for the D-Bus menu.

			Returns
			-------
			str
				The text direction for the D-Bus menu.
			"""
			return 'ltr'
		@wire_signature(dbus_property(access=PropertyAccess.READ), output='s')
		def Status(self) -> str:
			"""Return the status for the D-Bus menu.

			Returns
			-------
			str
				The status for the D-Bus menu.
			"""
			return 'normal'
		@wire_signature(dbus_property(access=PropertyAccess.READ), output='as')
		def IconThemePath(self) -> list[str]:
			"""Return the icon theme path for the D-Bus menu.

			Returns
			-------
			list[str]
				The icon theme path for the D-Bus menu.
			"""
			return []
		@wire_signature(method(), output='u(ia{sv}av)', parentId='i', recursionDepth='i', propertyNames='as')
		def GetLayout(self, parentId: int, recursionDepth: int, propertyNames: list[str]) -> list[Any]:
			"""Get layout.

			Parameters
			----------
			parentId : int
				Parent id used by this operation.
			recursionDepth : int
				Recursion depth used by this operation.
			propertyNames : list[str]
				Property names used by this operation.

			Returns
			-------
			list[object]
				Collected values in the order and structure defined by this
				operation.
			"""
			return [self.revision,self.layout(parentId,recursionDepth,propertyNames)]
		@wire_signature(method(), output='a(ia{sv})', ids='ai', propertyNames='as')
		def GetGroupProperties(self, ids: list[int], propertyNames: list[str]) -> list[list[Any]]:
			"""Get group properties.

			Parameters
			----------
			ids : list[int]
				Ids used by this operation.
			propertyNames : list[str]
				Property names used by this operation.

			Returns
			-------
			list[list[object]]
				Collected values in the order and structure defined by this
				operation.
			"""
			return [[i,self.props(i,propertyNames)] for i in (ids or list(self.nodes)) if i in self.nodes]
		@wire_signature(method(), output='v', id='i', name='s')
		def GetProperty(self, id: int, name: str) -> Variant:
			"""Get property.

			Parameters
			----------
			id : int
				Id used by this operation.
			name : str
				Name of the requested item, field or resource.

			Returns
			-------
			Variant
				Value produced by the requested operation.
			"""
			props=self.require(id)[0]
			if name in props:return props[name]
			if name in DEFAULTS:return Variant(*DEFAULTS[name])
			raise DBusError(INTERFACE+'.Error.UnknownProperty',name)
		@wire_signature(method(), id='i', eventId='s', data='v', timestamp='u')
		def Event(self, id: int, eventId: str, data: Variant, timestamp: int) -> None:
			"""Dispatch an activation event received through the D-Bus menu API.

			Parameters
			----------
			id : int
				Id used by this operation.
			eventId : str
				Event id used by this operation.
			data : Variant
				Input payload to inspect or transform.
			timestamp : int
				Timestamp used by this operation.
			"""
			self.require(id)
			transport.menu_event(id,eventId)
		@wire_signature(method(), output='ai', events='a(isvu)')
		def EventGroup(self, events: list[tuple[int, str, Variant, int]]) -> list[int]:
			"""Return the event group for the D-Bus menu.

			Parameters
			----------
			events : list[tuple[int, str, Variant, int]]
				Events used by this operation.

			Returns
			-------
			list[int]
				The event group for the D-Bus menu.
			"""
			errors=[]
			for i,event,data,stamp in events:
				if i not in self.nodes:errors.append(i)
				else:transport.menu_event(i,event)
			return errors
		@wire_signature(method(), output='b', id='i')
		async def AboutToShow(self, id: int) -> bool:
			"""Return the about to show for the D-Bus menu.

			Parameters
			----------
			id : int
				Id used by this operation.

			Returns
			-------
			bool
				The about to show for the D-Bus menu.
			"""
			self.require(id);return await transport.prepare(id)
		@wire_signature(method(), output='aiai', ids='ai')
		async def AboutToShowGroup(self, ids: list[int]) -> list[list[int]]:
			"""Return the about to show group for the D-Bus menu.

			Parameters
			----------
			ids : list[int]
				Ids used by this operation.

			Returns
			-------
			list[list[int]]
				The about to show group for the D-Bus menu.
			"""
			updates=[];errors=[]
			for i in ids:
				if i not in self.nodes:errors.append(i)
				elif await transport.prepare(i):updates.append(i)
			return [updates,errors]
		@wire_signature(signal(), output='ui')
		def LayoutUpdated(self, revision: int, parent: int) -> list[int]:
			"""Layout the updated.

			Parameters
			----------
			revision : int
				Revision used by this operation.
			parent : int
				Parent widget or controller that owns the created resource.

			Returns
			-------
			list[int]
				Collected values in the order and structure defined by this
				operation.
			"""
			return [revision,parent]
		@wire_signature(signal(), output='a(ia{sv})a(ias)')
		def ItemsPropertiesUpdated(self, updated: list[list[Any]], removed: list[list[Any]]) -> list[Any]:
			"""Return the items properties updated for the D-Bus menu.

			Parameters
			----------
			updated : list[list[object]]
				Updated used by this operation.
			removed : list[list[object]]
				Whether the associated resource has been removed.

			Returns
			-------
			list[object]
				The items properties updated for the D-Bus menu.
			"""
			return [updated,removed]
		@wire_signature(signal(), output='iu')
		def ItemActivationRequested(self, id: int, timestamp: int) -> list[int]:
			"""Return the item activation requested for the D-Bus menu.

			Parameters
			----------
			id : int
				Id used by this operation.
			timestamp : int
				Timestamp used by this operation.

			Returns
			-------
			list[int]
				The item activation requested for the D-Bus menu.
			"""
			return [id,timestamp]
	return DBusMenu()


class BusTransport:
	"""Asynchronous session-bus service; never touches Tcl/Tk.

	Parameters
	----------
	window : int
		Native client window ID registered with the desktop menu service.
	snapshot : dict
		Immutable application menu snapshot to publish on the bus.
	events : queue.Queue
		Thread-safe queue delivering worker events to the application.
	"""
	def __init__(self,window: int,snapshot: MenuSnapshot,events: queue.Queue) -> None:
		"""Initialize the bus transport.

		Parameters
		----------
		window : int
			Window used by this operation.
		snapshot : MenuSnapshot
			Captured immutable state to read, compare or restore.
		events : queue.Queue
			Events used by this operation.
		"""
		self.window = window; self.snapshot = snapshot; self.events = events
		self.menu_path = MENU_PATH; self.generation = 0; self.repair = None; self.activate_requested = False; self.event_path = None; self.native_menus = set()
		self.closed = threading.Event(); self.loop = None; self.interface = None; self.wake = None
		self.thread = threading.Thread(target=self.run,name='TyX global menu',daemon=True)

	def menu_event(self,number: int,event: str) -> None:
		"""Forward a desktop-menu event to its application action.

		Parameters
		----------
		number : int
			Number used by this operation.
		event : str
			Event that triggered this handler; omitted for a direct call.
		"""
		if event=='clicked':
			self.native_menus.clear();self.events.put(('menu-state',0,None))
			self.events.put(('click',number,None))
		elif self.event_path==self.menu_path:
			if event=='opened':self.native_menus.add(number)
			elif event=='closed':self.native_menus.discard(number)
			else:return
			self.events.put(('menu-state',len(self.native_menus),None))
			# Normal menu closure does not require a new registration.
	def recover_registration(self,activate: bool=False) -> None:
		"""Restore the exported menu registration after the registrar changes.

		Parameters
		----------
		activate : bool, optional
			Whether to enable activate for this operation.
		"""
		def request() -> None:
			"""Request the recover registration."""
			if self.repair is not None:
				self.activate_requested |= activate;self.repair.set()
		self.schedule(request)

	def start(self) -> None:
		"""Start the bus transport."""
		self.thread.start()
	def schedule(self,callback: Callable[[], None]) -> None:
		"""Schedule deferred bus transport work without duplicating its timer.

		Parameters
		----------
		callback : Callable[[], None]
			Callable invoked when the operation produces its result.
		"""
		loop=self.loop
		if loop is not None:
			try:loop.call_soon_threadsafe(callback)
			except RuntimeError:pass # The bus loop may have just shut down.
	def publish(self,snapshot: MenuSnapshot) -> None:
		"""Publish the current menu structure on the D-Bus connection.

		Parameters
		----------
		snapshot : MenuSnapshot
			Captured immutable state to read, compare or restore.
		"""
		self.snapshot=snapshot
		self.schedule(self.sync)
	def sync(self) -> None:
		"""Sync the bus transport."""
		if self.interface is not None and self.interface.revision!=self.snapshot[0]:self.interface.replace(self.snapshot)
	def answer(self,future: asyncio.Future[bool],value: bool) -> None:
		"""Complete a pending D-Bus request with its result.

		Parameters
		----------
		future : asyncio.Future[bool]
			Background task whose completion or result is being inspected.
		value : bool
			Value to validate, assign or convert.
		"""
		def done() -> None:
			"""Deliver completion of the pending D-Bus request."""
			if not future.done():future.set_result(value)
		self.schedule(done)
	async def prepare(self,number: int) -> bool:
		"""Prepare the bus transport.

		Parameters
		----------
		number : int
			Number used by this operation.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		import asyncio
		future: asyncio.Future[bool] = asyncio.get_running_loop().create_future()
		self.events.put(('prepare',number,future))
		try:return await asyncio.wait_for(future,1.5)
		except asyncio.TimeoutError:return False
	def stop(self) -> None:
		"""Stop the bus transport."""
		self.closed.set()
		if self.wake is not None:self.schedule(self.wake.set)
	def run(self) -> None:
		"""Run the bus transport."""
		import asyncio
		try:asyncio.run(self.serve())
		except Exception as error:self.events.put(('status','Local menus (global menu unavailable: '+str(error)+')',None))
		finally:
			self.events.put(('availability',False,None));self.loop=None

	async def serve(self) -> None:
		"""Serve menu-export requests on the desktop integration worker."""
		import asyncio
		from dbus_next import Message,MessageType
		from dbus_next.aio import MessageBus
		self.loop=asyncio.get_running_loop();self.wake=asyncio.Event();self.repair=asyncio.Event()
		while not self.closed.is_set():
			bus=None;registered=False;tasks=set()
			try:
				bus=await asyncio.wait_for(MessageBus().connect(),2)
				self.interface=make_interface(self);bus.export(self.menu_path,self.interface)
				aliases=[self.menu_path]
				async def call(destination: str,path: str,interface: str,member: str,signature: str='',body: list[object] | None=None) -> Message | None:
					"""Return the call for the serve.

					Parameters
					----------
					destination : str
						Destination used by this operation.
					path : str
						Filesystem path of the file or directory being processed.
					interface : str
						Interface used by this operation.
					member : str
						Member used by this operation.
					signature : str, optional
						Metadata or type signature used to identify the value.
					body : list[object] | None, optional
						Body content or syntax node being processed.

					Returns
					-------
					Message | None
						The call for the serve.
					"""
					return await asyncio.wait_for(bus.call(Message(destination=destination,path=path,interface=interface,member=member,signature=signature,body=body or [])),2)
				async def register(path: str | None=None) -> bool:
					"""Register the serve.

					Parameters
					----------
					path : str | None, optional
						Filesystem path of the file or directory being processed.

					Returns
					-------
					bool
						Whether the requested operation or condition succeeded.
					"""
					nonlocal registered
					try:
						reply=await call(REGISTRAR,REGISTRAR_PATH,REGISTRAR,'RegisterWindow','uo',[self.window,path or self.menu_path])
						registered=reply is not None and reply.message_type!=MessageType.ERROR
						self.events.put(('availability',registered,None))
						self.events.put(('status','KDE global menu connected' if registered else 'Local menus (desktop registrar unavailable)',None))
						return registered
					except (Exception,asyncio.CancelledError):
						registered=False;self.events.put(('availability',False,None));return False
				async def repair_menu() -> None:
					"""Schedule repair of the exported menu registration."""
					while not self.closed.is_set():
						await self.repair.wait();self.repair.clear()
						if not registered or self.native_menus:continue
						activate=self.activate_requested;self.activate_requested=False
						if activate:
							from tyx.platform.x11_activation import activate_client
							try:activate_client(self.window)
							except (OSError,AttributeError):pass
						self.generation+=1;path=MENU_PATH+'/r'+str(self.generation)
						# A new path forces Plasma to rediscover even an unchanged tree.
						# Do not unregister the window or change its active task to do it.
						bus.export(path,self.interface)
						if await register(path):
							self.menu_path=path;self.native_menus.clear();aliases.append(path)
							while len(aliases)>2:bus.unexport(aliases.pop(0))
						else:bus.unexport(path)
				def owner_changed(message: Message) -> None:
					"""Handle changes to the owner.

					Parameters
					----------
					message : Message
						User-facing or diagnostic message for the operation.
					"""
					nonlocal registered
					if message.message_type==MessageType.METHOD_CALL and message.interface==INTERFACE and message.member in ('Event','EventGroup'):
						self.event_path=message.path
					if message.message_type==MessageType.SIGNAL and message.interface=='org.freedesktop.DBus' and message.member=='NameOwnerChanged' and message.body[0]==REGISTRAR:
						registered=False;self.events.put(('availability',False,None))
						if message.body[2]:
							task=asyncio.create_task(register());tasks.add(task);task.add_done_callback(tasks.discard)
						else:self.events.put(('status','Local menus (desktop registrar unavailable)',None))
				bus.add_message_handler(owner_changed)
				await call('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','AddMatch','s',["type='signal',sender='org.freedesktop.DBus',interface='org.freedesktop.DBus',member='NameOwnerChanged',arg0='"+REGISTRAR+"'"])
				await register()
				tasks.add(asyncio.create_task(repair_menu()))
				disconnected=asyncio.create_task(bus.wait_for_disconnect());stopped=asyncio.create_task(self.wake.wait())
				tasks.update((disconnected,stopped))
				await asyncio.wait((disconnected,stopped),return_when=asyncio.FIRST_COMPLETED)
				if registered and self.closed.is_set():
					try:await asyncio.wait_for(call(REGISTRAR,REGISTRAR_PATH,REGISTRAR,'UnregisterWindow','u',[self.window]),.3)
					except Exception:pass
			except Exception as error:self.events.put(('status','Local menus (global menu unavailable: '+str(error)+')',None))
			finally:
				self.events.put(('availability',False,None));self.interface=None
				for task in tasks:task.cancel()
				if tasks:await asyncio.gather(*tasks,return_exceptions=True)
				if bus:bus.disconnect()
			# Reconnection is initiated by the GUI lifecycle, not a retry timer.
			break
