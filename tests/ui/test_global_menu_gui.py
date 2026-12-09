"""Real private D-Bus registrar/client tests with a live Tk menu model."""
from __future__ import annotations
from typing import Any, Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application

from tyx.platform.dbus_signature import wire_signature


import asyncio
import gc
import os
import queue
import shutil
import subprocess
import threading
from types import SimpleNamespace
import pytest
from tests.ui.test_gui import wait_for,pytestmark
from tyx.platform.global_menu import REGISTRAR, REGISTRAR_PATH, MENU_PATH, INTERFACE


@pytest.fixture(autouse=True)
def collect_tk_on_owner_thread() -> Iterator[Any]:
	# These tests create several complete Tk applications. Reclaim their cycles
	# on the Tk owner thread, before a subsequent bus worker can trigger GC.
	"""Collect the Tk on owner thread.

	Yields
	------
	object
		Fixture value made available to the test until cleanup.
	"""
	gc.collect()
	yield
	gc.collect()


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch,tmp_path: Path) -> Iterator[Any]:
	"""Return the desktop for the global menu GUI.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.

	Yields
	------
	object
		The desktop for the global menu GUI.
	"""
	pytest.importorskip('dbus_next')
	if not shutil.which('dbus-daemon'):pytest.skip('dbus-daemon is unavailable')
	from dbus_next import Message,MessageType
	from dbus_next.aio import MessageBus
	from dbus_next.service import ServiceInterface,method
	# The test sandbox permits TCP loopback, but not Unix-domain sockets.
	# Authentication changes are confined to this isolated test bus.
	from dbus_next.auth import AuthAnnonymous
	import dbus_next.aio
	class TestBus(MessageBus):
		def __init__(self,**options: Any) -> None:
			"""Initialize the test bus.

			Parameters
			----------
			**options : dict, optional
				Additional keyword options supplied to the underlying operation.
			"""
			super().__init__(auth=AuthAnnonymous(),**options)
	monkeypatch.setattr(dbus_next.aio,'MessageBus',TestBus)
	config=tmp_path/'dbus.conf'
	config.write_text('<busconfig><type>session</type><listen>tcp:host=127.0.0.1,port=0</listen><auth>ANONYMOUS</auth><allow_anonymous/><policy context="default"><allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/></policy></busconfig>')
	process=subprocess.Popen(['dbus-daemon','--config-file='+str(config),'--nofork','--print-address=1'],stdout=subprocess.PIPE,text=True)
	address=process.stdout.readline().strip();monkeypatch.setenv('DBUS_SESSION_BUS_ADDRESS',address)
	state=SimpleNamespace(address=address,window=None,service=None,registrations=[],unregistered=[],errors=[])
	loop=asyncio.new_event_loop();ready=threading.Event()
	class Registrar(ServiceInterface):
		def __init__(self) -> None:
			"""Initialize the registrar."""
			super().__init__(REGISTRAR)
		@wire_signature(method(), window="u", path="o")
		def RegisterWindow(self,window: int,path: str) -> None:
			"""Register the window.

			Parameters
			----------
			window : int
				Test case window supplied to this regression check.
			path : str
				Filesystem path of the file or directory being processed.
			"""
			state.window=window;state.path=path;state.registrations.append((window,path))
		@wire_signature(method(), window="u")
		def UnregisterWindow(self,window: int) -> None:
			"""Unregister the window.

			Parameters
			----------
			window : int
				Test case window supplied to this regression check.
			"""
			state.unregistered.append(window)
	def run() -> None:
		"""Simulate a subprocess result for the enclosing test."""
		asyncio.set_event_loop(loop)
		async def setup() -> None:
			"""Return the setup for the run."""
			state.bus=await TestBus(bus_address=address).connect()
			def capture(msg: Any) -> None:
				"""Capture the result or arguments produced by the tested operation.

				Parameters
				----------
				msg : object
					Test case msg supplied to this regression check.
				"""
				if msg.message_type==MessageType.METHOD_CALL and msg.interface==REGISTRAR and msg.member=='RegisterWindow':state.service=msg.sender
			state.bus.add_message_handler(capture)
			state.bus.export(REGISTRAR_PATH,Registrar());await state.bus.request_name(REGISTRAR)
		try:loop.run_until_complete(setup());ready.set();loop.run_forever()
		except Exception as error:state.errors.append(error);ready.set()
		finally:
			if hasattr(state,'bus'):state.bus.disconnect()
			pending=asyncio.all_tasks(loop)
			for task in pending:task.cancel()
			if pending:loop.run_until_complete(asyncio.gather(*pending,return_exceptions=True))
			loop.close()
	thread=threading.Thread(target=run,daemon=True);thread.start();assert ready.wait(5) and not state.errors
	async def call(member: Any,signature: str='',body: Any | None=None) -> Any:
		"""Return the call for the desktop.

		Parameters
		----------
		member : object
			Test case member supplied to this regression check.
		signature : str, optional
			Metadata or type signature used to identify the value.
		body : object | None, optional
			Body content or syntax node being processed.

		Returns
		-------
		object
			The call for the desktop.
		"""
		return await state.bus.call(Message(destination=state.service,path=state.path,interface=INTERFACE,member=member,signature=signature,body=body or []))
	state.submit=lambda coroutine:asyncio.run_coroutine_threadsafe(coroutine,loop)
	state.call=lambda member,signature='',body=None:state.submit(call(member,signature,body))
	try:yield state
	finally:
		loop.call_soon_threadsafe(loop.stop);thread.join(3);process.terminate();process.wait(3);process.stdout.close()


def result(app: Application,future: Any) -> Any:
	"""Return the result for the global menu GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	future : object
		Background task whose completion or result is being inspected.

	Returns
	-------
	object
		The result for the global menu GUI.
	"""
	wait_for(app,future.done,5);reply=future.result()
	from dbus_next import MessageType
	assert reply.message_type!=MessageType.ERROR,(reply.error_name,reply.body)
	return reply.body


def locate(layout: Any,label: str) -> Any:
	"""Return the locate for the global menu GUI.

	Parameters
	----------
	layout : object
		Test case layout supplied to this regression check.
	label : str
		Label identifying the item or reference target.

	Returns
	-------
	object
		The locate for the global menu GUI.
	"""
	if layout[1].get('label') and layout[1]['label'].value==label:return layout
	for child in layout[2]:
		found=locate(child.value,label)
		if found:return found


def test_real_registrar_layout_actions_state_and_service_restart(desktop: Any,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify real registrar layout actions state and service restart.

	Parameters
	----------
	desktop : object
		Test case desktop supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from dbus_next import Variant
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'));app=Application()
	try:
		app.deiconify();wait_for(app,lambda:bool(desktop.registrations),5)
		bridge=app.global_menu
		assert desktop.registrations[-1][1]==MENU_PATH
		assert desktop.window!=app.winfo_id() # Registrar needs the client wrapper.
		wait_for(app,lambda:bridge.available,5)
		assert not app.menu_widget.winfo_ismapped() # Desktop owns the menu presentation.
		revision,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]))
		assert locate(layout,'File') and locate(layout,'Save')
		assert result(app,desktop.call('GetProperty','is',[locate(layout,'Save')[0],'type']))[0].value=='standard'
		source=locate(layout,'Source view');identity=source[0]
		assert source[1]['toggle-type'].value=='checkmark'
		assert source[1]['toggle-state'].value==0
		result(app,desktop.call('Event','isvu',[identity,'clicked',Variant('i',0),0]))
		wait_for(app,lambda:app.source_mode.get())
		wait_for(app,lambda:bridge.snapshot[0]>revision)
		newrev,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]))
		assert locate(layout,'Source view')[0]==identity
		assert locate(layout,'Source view')[1]['toggle-state'].value==1
		# Local menu edits and re-created bars propagate without stale action IDs.
		app.setup_menu();app.update();newrev,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]))
		newsource=locate(layout,'Source view');assert newsource[0]!=identity
		assert not app.menu_widget.winfo_ismapped()
		reply=desktop.call('Event','isvu',[identity,'clicked',Variant('i',0),0]);wait_for(app,reply.done,5)
		assert reply.result().error_name==INTERFACE+'.Error.InvalidMenuItem'
		# No menu export/rebuild is scheduled by ordinary hover.
		before=bridge.revision;app.menu_widget.open(0);surface=app.menu_widget.controller.windows[0]
		for _ in range(12):surface.activate(0)
		app.update();assert bridge.revision==before
		app.menu_widget.controller.close()
		# Registrar disappearance and return must not disable local menus.
		future=desktop.submit(desktop.bus.release_name(REGISTRAR));result_value=future.result(3)
		wait_for(app,lambda:'unavailable' in bridge.status,5)
		assert app.menu_widget.winfo_ismapped()
		assert app.pack_slaves()[0] is app.menu_widget
		count=len(desktop.registrations)
		desktop.submit(desktop.bus.request_name(REGISTRAR)).result(3)
		wait_for(app,lambda:len(desktop.registrations)>count and bridge.available,5)
		assert not app.menu_widget.winfo_ismapped()
		app.destroy();bridge.transport.thread.join(3)
		assert not bridge.transport.thread.is_alive()
		assert desktop.window in desktop.unregistered
	finally:
		if not app.global_menu.closed:app.destroy()


def test_dynamic_prepare_and_modal_action_guard(desktop: Any,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify dynamic prepare and modal action guard.

	Parameters
	----------
	desktop : object
		Test case desktop supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tkinter as tk
	from dbus_next import Variant
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'));app=Application()
	try:
		wait_for(app,lambda:bool(desktop.registrations),5)
		bar=app.menu_widget;menu=bar.items[0]['menu'];calls=[]
		menu.postcommand=lambda:menu.entryconfigure(0,label='Generated New')
		_,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]));fileid=locate(layout,'File')[0]
		assert result(app,desktop.call('AboutToShow','i',[fileid]))==[True]
		_,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]));new=locate(layout,'Generated New')
		menu.entryconfigure(0,command=lambda:calls.append(1));app.update()
		dialog=tk.Toplevel(app);dialog.update();dialog.grab_set()
		result(app,desktop.call('Event','isvu',[new[0],'clicked',Variant('i',0),0]))
		wait_for(app,app.global_menu.events.empty,5);assert calls==[]
		# A local popup over the modal must not bypass that guard either.
		from tyx.ui.menus import Menu
		popup=Menu(dialog);popup.add_command(label='Modal action')
		popup.tk_popup(100,100);app.update()
		result(app,desktop.call('Event','isvu',[new[0],'clicked',Variant('i',0),0]))
		wait_for(app,app.global_menu.events.empty,5);assert calls==[]
		assert app.grab_current() is popup.surface
		popup.unpost();dialog.grab_release();dialog.destroy()
		result(app,desktop.call('Event','isvu',[new[0],'clicked',Variant('i',0),0]));wait_for(app,lambda:calls==[1],5)
	finally:app.destroy()


@pytest.mark.parametrize('missing',['bus','bindings'])
def test_without_bus_or_bindings_local_menus_remain_available(tmp_path: Path,monkeypatch: pytest.MonkeyPatch,missing: Any) -> None:
	"""Verify without bus or bindings local menus remain available.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	missing : object
		Test case missing supplied to this regression check.
	"""
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'))
	if missing=='bus':monkeypatch.delenv('DBUS_SESSION_BUS_ADDRESS',raising=False)
	else:
		from tyx.platform import global_menu
		original=global_menu.importlib.util.find_spec
		monkeypatch.setattr(global_menu.importlib.util,'find_spec',lambda name:None if name=='dbus_next' else original(name))
		monkeypatch.setenv('DBUS_SESSION_BUS_ADDRESS','unix:path=/nonexistent-test-bus')
	app=Application()
	try:
		app.deiconify();app.update();assert app.global_menu.transport is None
		assert not app.global_menu.observing
		app.menu_widget.open(0);assert app.menu_widget.controller.is_open
	finally:app.destroy()


def test_repeated_global_actions_keep_focus_registration_and_topology(desktop: Any,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify repeated global actions keep focus registration and topology.

	Parameters
	----------
	desktop : object
		Test case desktop supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tkinter as tk
	from dbus_next import Variant,Message,MessageType
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'));app=Application();panel=None
	try:
		wait_for(app,lambda:app.global_menu.available,5)
		app.editor.focus_force();app.update()
		# A second Tk application represents the panel holding native focus.
		panel=tk.Tk();entry=tk.Entry(panel);entry.pack();entry.focus_force();panel.update();app.update()
		assert app.focus_get() is None and panel.focus_get() is entry
		assert app.focus_lastfor() is app.editor
		menu=app.menu_widget.items[0]['menu'];calls=[]
		menu.entryconfigure(0,command=lambda:calls.append(app.command_focus()))
		app.update()
		_,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]));identity=locate(layout,'New')[0]
		before=len(desktop.registrations);signals=[]
		async def listen() -> None:
			"""Return the listen for the global menu GUI."""
			def receive(msg: Any) -> None:
				"""Return the receive for the listen.

				Parameters
				----------
				msg : object
					Test case msg supplied to this regression check.
				"""
				if msg.message_type==MessageType.SIGNAL and msg.interface==INTERFACE:signals.append(msg.member)
			desktop.bus.add_message_handler(receive)
			await desktop.bus.call(Message(destination='org.freedesktop.DBus',path='/org/freedesktop/DBus',interface='org.freedesktop.DBus',member='AddMatch',signature='s',body=["type='signal',interface='"+INTERFACE+"'"]))
		desktop.submit(listen()).result(3)
		for i in range(3):
			result(app,desktop.call('Event','isvu',[identity,'clicked',Variant('i',0),0]))
			wait_for(app,lambda:len(calls)==i+1,5)
			assert calls[-1] is app.editor
			assert panel.focus_get() is entry and app.focus_get() is None
			_,again=result(app,desktop.call('GetLayout','iias',[0,-1,[]]))
			assert locate(again,'New')[0]==identity and len(desktop.registrations)>=before
			assert not app.menu_widget.winfo_ismapped()
		# Check-value updates use property signals rather than rebuilding the root.
		source=locate(again,'Source view')[0]
		result(app,desktop.call('Event','isvu',[source,'clicked',Variant('i',0),0]))
		wait_for(app,lambda:'ItemsPropertiesUpdated' in signals,5)
		assert 'LayoutUpdated' not in signals
		assert app.global_menu.available
	finally:
		if panel is not None:panel.destroy()
		app.destroy()


def test_workaround_recovers_stale_consumer_after_action_and_open(desktop: Any,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify workaround recovers stale consumer after action and open.

	Parameters
	----------
	desktop : object
		Test case desktop supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from dbus_next import Variant,Message,MessageType
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'));app=Application()
	try:
		wait_for(app,lambda:app.global_menu.available,5)
		_,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]));item=locate(layout,'New')[0]
		# Simulate a shell cache which only rediscovers after endpoint changes.
		app.menu_widget.items[0]['menu'].entryconfigure(0,command=lambda:None)
		activations=[]
		from tyx.platform import x11_activation
		monkeypatch.setattr(x11_activation,'activate_client',lambda window:activations.append(window) or True)
		original_path=desktop.path;original_service=desktop.service;window=desktop.window
		result(app,desktop.call('Event','isvu',[item,'clicked',Variant('i',0),0]))
		wait_for(app,lambda:desktop.path!=original_path,5)
		assert desktop.window==window and desktop.service==original_service
		assert not desktop.unregistered and not app.menu_widget.winfo_ismapped()
		_,fresh=result(app,desktop.call('GetLayout','iias',[0,-1,[]]))
		assert locate(fresh,'New')[0]==item
		# One old endpoint stays valid for delayed close events; no unbounded aliases.
		async def old_call() -> Any:
			"""Return the old call for the global menu GUI.

			Returns
			-------
			object
				The old call for the global menu GUI.
			"""
			return await desktop.bus.call(Message(destination=desktop.service,path=original_path,interface=INTERFACE,member='GetLayout',signature='iias',body=[0,-1,[]]))
		assert result(app,desktop.submit(old_call()))[1][0]==0
		import time
		# Late closing traffic for a retired path must not trigger a repair loop.
		async def old_close() -> Any:
			"""Return the old close for the global menu GUI.

			Returns
			-------
			object
				The old close for the global menu GUI.
			"""
			return await desktop.bus.call(Message(destination=desktop.service,path=original_path,interface=INTERFACE,member='Event',signature='isvu',body=[0,'closed',Variant('i',0),0]))
		result(app,desktop.submit(old_close()));count=len(desktop.registrations)
		until=time.monotonic()+.35
		while time.monotonic()<until:app.update();time.sleep(.02)
		assert len(desktop.registrations)==count and activations==[window]
		# Cancellation also refreshes the shell, but must not activate the app.
		path=desktop.path
		result(app,desktop.call('Event','isvu',[0,'closed',Variant('i',0),0]))
		wait_for(app,lambda:desktop.path!=path,5)
		assert activations==[window]
		path=desktop.path;file=tmp_path/'opened.typ';file.write_text('A newly opened document\n')
		app.open_path(file)
		wait_for(app,lambda:desktop.path!=path,5)
		assert app.document.path==file and app.document.text.startswith('A newly')
		assert activations==[window,window]
		_,fresh=result(app,desktop.call('GetLayout','iias',[0,-1,[]]));assert locate(fresh,'Open…')
		# Typing doesn't request rediscovery.
		count=len(desktop.registrations);app.editor.insert('end-1c','typed')
		import time
		until=time.monotonic()+.4
		while time.monotonic()<until:app.update();time.sleep(.02)
		assert len(desktop.registrations)==count
		# The oldest endpoint was retired after the second recovery.
		future=desktop.submit(old_call());wait_for(app,future.done,5)
		assert future.result().message_type==MessageType.ERROR
	finally:app.destroy()


def test_recovery_waits_for_modal_close_and_coalesces(desktop: Any,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify recovery waits for modal close and coalesces.

	Parameters
	----------
	desktop : object
		Test case desktop supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tkinter as tk
	import time
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'));app=Application()
	try:
		wait_for(app,lambda:app.global_menu.available,5)
		dialog=tk.Toplevel(app);dialog.update();dialog.grab_set();count=len(desktop.registrations)
		for _ in range(8):app.global_menu.request_recovery()
		until=time.monotonic()+.4
		while time.monotonic()<until:app.update();time.sleep(.02)
		assert len(desktop.registrations)==count
		dialog.grab_release();dialog.destroy()
		wait_for(app,lambda:len(desktop.registrations)>count,5)
		assert len(desktop.registrations)==count+1
		assert not app.menu_widget.winfo_ismapped()
	finally:app.destroy()


def test_recovery_does_not_interrupt_an_open_desktop_menu(desktop: Any,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify recovery does not interrupt an open desktop menu.

	Parameters
	----------
	desktop : object
		Test case desktop supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import time
	from dbus_next import Variant
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'));app=Application()
	try:
		wait_for(app,lambda:app.global_menu.available,5)
		_,layout=result(app,desktop.call('GetLayout','iias',[0,-1,[]]));file=locate(layout,'File')[0]
		result(app,desktop.call('Event','isvu',[file,'opened',Variant('i',0),0]))
		wait_for(app,lambda:app.global_menu.global_open_count==1,5)
		count=len(desktop.registrations);app.global_menu.request_recovery(False)
		until=time.monotonic()+.4
		while time.monotonic()<until:app.update();time.sleep(.02)
		assert len(desktop.registrations)==count
		result(app,desktop.call('Event','isvu',[file,'closed',Variant('i',0),0]))
		wait_for(app,lambda:len(desktop.registrations)>count,5)
		assert len(desktop.registrations)==count+1
	finally:app.destroy()
