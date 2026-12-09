"""Exercise preference controls and panel toggles in an available Tk display."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.settings.preferences import Preferences


def test_build_thread_setting_applies_and_persists(app: Application) -> None:
	"""Verify build thread setting applies and persists.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Build')
	assert dialog.render_threads.get()=='4'
	dialog.render_threads.set('6');assert dialog.apply()
	assert app.renderer.workers==6 and Preferences(app.preferences.path).render_threads==6
	dialog.render_threads.set('0');assert dialog.apply() is False
	assert app.renderer.workers==6 and Preferences(app.preferences.path).render_threads==6
	dialog.destroy()


def test_collapse_buttons_close_nested_trees_and_survive_refresh(app: Application) -> None:
	"""Verify collapse buttons close nested trees and survive refresh.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'= First <one>\n== Nested <two>\n$ x $ <eq-x>\nSee @eq-x.\n')
	wait_for(app,lambda:app.references_available())
	for panel in app.navigation_panels():
		assert any(panel.tree.item(row,'open') for row in panel.keys)
		panel.collapse_button.invoke()
		assert all(not panel.tree.item(row,'open') for row in panel.keys)
		panel.populate(app.project_documents)
		assert all(not panel.tree.item(row,'open') for row in panel.keys)


def test_default_panel_shortcuts_toggle_and_can_be_remapped(app: Application) -> None:
	"""Verify default panel shortcuts toggle and can be remapped.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.editor.focus_force();app.update()
	for name,key in [('outline','F8'),('references','F9'),('build_output','F4')]:
		panel=app.dock_host.panels[name];panel.dock('hidden')
		app.editor.event_generate(f'<{key}>');app.update();assert panel.position!='hidden'
		app.editor.event_generate(f'<{key}>');app.update();assert panel.position=='hidden'
	dialog=app.show_preferences('Keyboard shortcuts')
	dialog.shortcut_values['outline_panel']='<F7>';assert dialog.apply(True)
	app.editor.focus_force();app.update()
	app.editor.event_generate('<F8>');app.update();assert app.dock_host.panels['outline'].position=='hidden'
	app.editor.event_generate('<F7>');app.update();assert app.dock_host.panels['outline'].position!='hidden'
