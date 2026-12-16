"""Brand artwork, retained progress animation and the real splash subprocess."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


from queue import SimpleQueue
import time
import tkinter as tk

from tests.ui.test_gui import app,wait_for,pytestmark
from tyx.ui.splash.window import SplashScreen
from tyx.ui.splash.process import SplashProcess


def test_logo_progress_and_animation_keep_canvas_items_stable(app: Application) -> None:
	"""Verify logo progress and animation keep canvas items stable.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	window=tk.Toplevel(app);window.withdraw()
	screen=SplashScreen(window)
	assert screen.logo is not None
	items=screen.canvas.find_all()
	screen.progress(60,'Opening Notes.typ…')
	assert screen.value==60 and screen.canvas.itemcget(screen.status,'text')=='Opening Notes.typ…'
	screen.progress(20,'Preparing text');assert screen.value==60
	from tyx.ui.completion_dispatch import gui_notifier
	messages=SimpleQueue();notify=gui_notifier(window,lambda:screen.deliver(messages))
	position=screen.canvas.coords(screen.shine)
	wait_for(app,lambda:screen.canvas.coords(screen.shine)!=position)
	assert screen.canvas.find_all()==items
	messages.put(None);notify()
	wait_for(app,lambda:screen.closed)
	assert not window.winfo_exists() and app.winfo_exists()


def test_real_splash_process_stays_alive_and_closes_on_parent_eof(app: Application) -> None:
	"""Verify real splash process stays alive and closes on parent eof.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	with SplashProcess() as screen:
		assert screen.process is not None
		screen.progress(45,'Preparing the workspace…')
		end=time.monotonic()+.5
		while time.monotonic()<end:app.update();time.sleep(.01)
		assert screen.process.poll() is None
	assert screen.process.wait(timeout=5)==0


def test_splash_never_repositions_after_it_is_shown(app: Application) -> None:
	"""Verify splash never repositions after it is shown.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	window=tk.Toplevel(app);window.withdraw();window.overrideredirect(True)
	screen=SplashScreen(window)
	window.deiconify();app.update()
	position=(window.winfo_rootx(),window.winfo_rooty())
	left,top,width,height=screen.bounds
	assert abs(position[0]+screen.width/2-(left+width/2))<=1
	assert abs(position[1]+screen.height/2-(top+height/2))<=1
	items=screen.canvas.find_all()
	for value in (15,35,70,100):
		screen.progress(value,'Loading document')
		app.update()
		assert (window.winfo_rootx(),window.winfo_rooty())==position
		assert screen.canvas.find_all()==items
	screen.close()


def test_scaled_splash_fits_its_chosen_monitor_without_moving(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify scaled splash fits its chosen monitor without moving.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.splash import position as startup_position
	area=(-1920,0,1280,720)
	monkeypatch.setattr(startup_position,'startup_area',lambda root:area)
	old=app.tk.call('tk','scaling');window=tk.Toplevel(app)
	window.withdraw();window.overrideredirect(True)
	try:
		app.tk.call('tk','scaling',10/3)
		screen=SplashScreen(window);window.deiconify();app.update()
		assert screen.width<area[2] and screen.height<area[3]
		assert abs(window.winfo_rootx()+screen.width/2-(area[0]+area[2]/2))<=1
		assert abs(window.winfo_rooty()+screen.height/2-(area[1]+area[3]/2))<=1
		position=(window.winfo_rootx(),window.winfo_rooty())
		screen.progress(90,'Loading');app.update()
		assert (window.winfo_rootx(),window.winfo_rooty())==position
		screen.close()
	finally:
		app.tk.call('tk','scaling',old)
		if window.winfo_exists():window.destroy()


def test_application_uses_the_preselected_center_from_its_first_map(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify application uses the preselected center from its first map.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'settings'))
	class Screen:
		def placement(self,timeout: int=0) -> Any:
			"""Return the placement for the screen.

			Returns
			-------
			object
				The placement for the screen.
			"""
			return (100,80,1400,1000)
		def progress(self,*args: Any) -> None:
			"""Progress the screen.

			Parameters
			----------
			*args : tuple, optional
				Additional positional values supplied by the caller.
			"""
			pass
	root=Application(_startup_splash=Screen())
	try:
		root.update()
		assert abs(root.winfo_rootx()+root.winfo_width()/2-800)<=1
		assert abs(root.winfo_rooty()+root.winfo_height()/2-580)<=1
		assert root._startup_splash is None
		assert not hasattr(root,'_splash_position_binding')
	finally:root.destroy()


def test_real_splash_stays_fixed_while_the_editor_initializes(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify real splash stays fixed while the editor initializes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import json
	from tyx.ui.splash import process as splash
	from tyx.ui.app import Application
	log=tmp_path/'splash-positions.json'
	worker='''import sys,json
sys.path.insert(0,sys.argv[1])
from pathlib import Path
from tyx.splash_window import SplashScreen,main
initialize=SplashScreen.__init__
def init(self,root):
 initialize(self,root)
 positions=[]
 def record():
  if self.closed:return
  if root.winfo_ismapped():
   positions.append([root.winfo_rootx(),root.winfo_rooty()])
   Path(LOG).write_text(json.dumps(positions))
  root.after(20,record)
 root.after(20,record)
SplashScreen.__init__=init
main()
'''.replace('LOG',repr(str(log)))
	monkeypatch.setattr(splash,'WORKER',worker)
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'settings'))
	with SplashProcess() as screen:
		bounds=screen.placement()
		assert bounds is not None
		root=Application(_startup_splash=screen)
		try:
			root.update()
			left,top,width,height=bounds
			assert abs(root.winfo_rootx()+root.winfo_width()/2-(left+width/2))<=1
			assert abs(root.winfo_rooty()+root.winfo_height()/2-(top+height/2))<=1
			def samples_ready() -> Any:
				"""Return the samples ready for the splash GUI.

				Returns
				-------
				object
					The samples ready for the splash GUI.
				"""
				try:return len(json.loads(log.read_text()))>=4
				except (OSError,ValueError):return False
			wait_for(app,samples_ready)
			for value in (80,90,100):screen.progress(value,'Loading')
			root.geometry('850x600+20+30');root.update()
			end=time.monotonic()+.15
			while time.monotonic()<end:app.update();time.sleep(.01)
			positions=json.loads(log.read_text())
			assert len({tuple(position) for position in positions})==1
		finally:root.destroy()
	assert screen.process.wait(timeout=5)==0
