"""Toolbar movement preserves documents and persists independent band layout."""
from __future__ import annotations
from types import SimpleNamespace
from typing import TYPE_CHECKING
from tkinter import ttk
from tests.ui.test_gui import app,pytestmark
from tyx.settings.preferences import Preferences
from tyx.ui.dialogs.preferences import PreferencesDialog
from tyx.ui.dialogs.readability import ReadingLevelDialog

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


def test_bands_share_row_and_tabs_expand_with_window(app: Application) -> None:
	"""Verify bands share row and tabs expand with window.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.new();app.update()
	dock=app.toolbar_dock
	dock.move('tabs','top',0,1);app.update()
	assert dock.bands['main'].pack_info()['in']==dock.bands['tabs'].pack_info()['in']
	assert app.notebook.winfo_width()>100
	before=dock.bands['tabs'].winfo_width()
	app.geometry(f'{app.winfo_width()+180}x{app.winfo_height()}');app.update()
	assert dock.bands['tabs'].winfo_width()>=before+170
	selected=app.notebook.select();document=app.document
	dock.move('tabs','bottom',1);app.update()
	assert app.notebook.select()==selected and app.document is document
	assert app.notebook.winfo_width()>=app.winfo_width()-25
	loaded=Preferences(app.preferences.path)
	assert loaded.toolbar_layout==dock.positions
	app.preferences.save(mode='text')
	assert Preferences(app.preferences.path).toolbar_layout==dock.positions


def test_drag_grip_float_redock_lock_and_visibility(app: Application) -> None:
	"""Verify drag grip float redock lock and visibility.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.new();app.update();dock=app.toolbar_dock;band=dock.bands['tabs']
	before=app.notebook.tabs()
	x=app.winfo_rootx()+app.winfo_width()+30;y=app.winfo_rooty()+200
	band.press(SimpleNamespace(x_root=10,y_root=10))
	band.motion(SimpleNamespace(x_root=x,y_root=y))
	assert dock.ghost.winfo_exists()
	band.release(SimpleNamespace(x_root=x,y_root=y));app.update()
	assert band.floating and app.notebook.tabs()==before
	assert dock.positions['tabs']['edge']=='floating'
	dock.locked.set(True);dock.lock_changed()
	dock.move('tabs','bottom');assert band.floating
	band.press(SimpleNamespace(x_root=20,y_root=20));assert band.origin is None
	assert Preferences(app.preferences.path).toolbars_locked
	dock.locked.set(False);dock.lock_changed();dock.move('tabs','bottom');app.update()
	assert not band.floating and app.notebook.tabs()==before
	app.toolbar_visible.set(False);app.toggle_toolbar();app.update()
	assert not dock.bands['main'].winfo_ismapped()
	app.toolbar_visible.set(True);app.toggle_toolbar();app.update()
	assert dock.bands['main'].winfo_ismapped()


def test_saved_locations_restore_and_menu_lock(app: Application) -> None:
	"""Verify saved locations restore and menu lock.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();dock=app.toolbar_dock
	dock.move('main','bottom',1);dock.move('tabs','top',0)
	index=next(i for i,item in enumerate(app.view_menu.items) if item['label']=='Lock toolbar location')
	app.view_menu.invoke(index)
	assert dock.locked.get()
	loaded=Preferences(app.preferences.path)
	assert loaded.toolbar_layout['main']['edge']=='bottom' and loaded.toolbars_locked
	app.setup_menu()
	assert any(item['label']=='Lock toolbar location' for item in app.view_menu.items)
	# Rebuild from persisted values using the same initialization path as startup.
	dock.positions=loaded.toolbar_layout;dock.locked.set(loaded.toolbars_locked);dock.layout();app.update()
	assert dock.bands['main'].pack_info()['in']==dock.rows['bottom',1]


def test_panels_help_does_not_share_a_control_row(app: Application) -> None:
	"""Verify panels help does not share a control row.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=PreferencesDialog(app);app.update()
	frame=dialog.pages['Panels']
	combos=[child for child in frame.winfo_children() if isinstance(child,ttk.Combobox)]
	labels=[child for child in frame.winfo_children() if isinstance(child,ttk.Label)]
	assert max(int(child.grid_info()['row']) for child in combos)<int(labels[-1].grid_info()['row'])
	dialog.destroy()


def test_reading_report_has_markdown_tags(app: Application) -> None:
	"""Verify reading report has markdown tags.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=ReadingLevelDialog(app)
	assert dialog.explanation.tag_ranges('h2')
	assert dialog.explanation.tag_ranges('code')
	assert dialog.explanation.tag_ranges('list')
	assert dialog.explanation.tag_ranges('strong')
	assert '## ' not in dialog.explanation.get('1.0','end')
	dialog.destroy()


def test_menu_switching_reuses_fonts_and_does_not_flush_idle_work(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify menu switching reuses fonts and does not flush idle work.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.update();bar=app.menu_widget
	bar.open(0);surface=bar.controller.windows[0];face=surface.face;small=surface.small
	idle=[]
	monkeypatch.setattr(surface,'update_idletasks',lambda:idle.append(True))
	for index in (1,2,0,1):bar.open(index)
	assert surface.face is face and surface.small is small
	assert not idle
	bar.controller.close()


def test_restart_restores_floating_and_docked_bands(app: Application) -> None:
	"""Verify restart restores floating and docked bands.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.app import Application
	dock=app.toolbar_dock
	dock.move('main','floating',x=100,y=100)
	dock.move('tabs','bottom',1)
	dock.locked.set(True);dock.lock_changed();app.update()
	reopened=Application()
	try:
		reopened.update()
		assert reopened.toolbar_dock.bands['main'].floating
		assert reopened.toolbar_dock.positions['tabs']['edge']=='bottom'
		assert reopened.toolbar_dock.positions['tabs']['row']==1
		assert reopened.toolbar_dock.locked.get()
		assert reopened.notebook.winfo_ismapped()
	finally:reopened.destroy()
