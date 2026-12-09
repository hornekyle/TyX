from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


from types import SimpleNamespace
from tkinter import font,ttk
from tests.ui.test_gui import app,wait_for,pytestmark
from tyx.ui.icons import IconButton
from tyx.settings.preferences import Preferences


def test_icon_button_sizes_follow_their_icon_and_text_after_font_changes(app: Application) -> None:
	"""Verify icon button sizes follow their icon and text after font changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.style.theme_use('KDE Plasma')
	frame=ttk.Frame(app);frame.pack()
	short=IconButton(frame,text='OK');long=IconButton(frame,text='Restore all defaults')
	short.pack(side='left');long.pack(side='left');app.update()
	for pointsize in (10,18,26):
		app.kde_theme.ui_font.configure(size=pointsize)
		app.kde_theme.schedule_layout();app.update()
		for button in (short,long):
			assert int(button.cget('width'))==0
			face=font.Font(root=app,font=app.style.lookup(button.cget('style') or 'TButton','font'))
			assert button.winfo_reqwidth()>=face.measure(button.cget('text'))+16
			assert button.winfo_reqheight()>=max(face.metrics('linespace'),16)
		assert long.winfo_reqwidth()>short.winfo_reqwidth()
	frame.destroy()


def test_edge_resize_and_float_geometry_are_saved(app: Application) -> None:
	"""Verify edge resize and float geometry are saved.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();host=app.dock_host
	panel=host.panels['build_output'];panel.dock('bottom');app.update()
	for edge,delta in [('left',40),('right',-30),('bottom',-25)]:
		host.start_resize(SimpleNamespace(x_root=100,y_root=100),edge)
		host.resize(SimpleNamespace(x_root=100+delta,y_root=100+delta),edge)
	app.save_docks()
	loaded=Preferences(app.preferences.path)
	assert loaded.dock_sizes==host.sizes
	panel.dock('floating');app.update()
	panel.tk.call('wm','geometry',panel._w,'640x280+70+80');app.update()
	wait_for(app,lambda:Preferences(app.preferences.path).dock_geometry.get('build_output','').startswith('640x280'))
	panel.dock('bottom');app.update()
	panel.dock('floating');app.update()
	assert str(panel.tk.call('wm','geometry',panel._w)).startswith('640x280')
	panel.dock('hidden');app.update()
	assert Preferences(app.preferences.path).dock_geometry['build_output'].startswith('640x280')


def test_layout_dimensions_are_restored_by_a_new_application(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify layout dimensions are restored by a new application.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'))
	prefs=Preferences();prefs.save(docks={'references':'left','outline':'right','build_output':'floating'},dock_sizes={'left':330,'right':310,'top':150,'bottom':230},dock_geometry={'build_output':'620x290+30+40'})
	for _ in range(2):
		window=Application()
		try:
			window.update();host=window.dock_host
			assert int(host.edges['left'].cget('width'))==330
			assert int(host.edges['right'].cget('width'))==310
			assert int(host.edges['bottom'].cget('height'))==230
			panel=host.panels['build_output']
			assert panel.floating
			assert str(panel.tk.call('wm','geometry',panel._w)).startswith('620x290')
		finally:window.destroy()


def test_preferences_footer_buttons_are_visible_at_large_interface_font(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify preferences footer buttons are visible at large interface font.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	config=tmp_path/'desktop';config.mkdir()
	monkeypatch.setenv('XDG_CONFIG_HOME',str(config))
	(config/'kdeglobals').write_text('[General]\nfont=Helvetica,18,-1,5,50,0\n')
	app.deiconify();app.style.theme_use('KDE Plasma');app.kde_theme.refresh()
	wait_for(app,lambda:app.kde_theme.ui_font.cget('size')==18)
	dialog=app.show_preferences('Appearance');app.update()
	buttons=[widget for frame in dialog.winfo_children() for widget in frame.winfo_children() if isinstance(widget,IconButton) and widget.cget('text') in ('Apply','OK','Cancel')]
	assert len(buttons)==3
	for button in buttons:
		assert button.winfo_ismapped()
		assert button.winfo_height()>=button.winfo_reqheight()
		assert button.winfo_rooty()+button.winfo_height()<=dialog.winfo_rooty()+dialog.winfo_height()
	dialog.destroy()
