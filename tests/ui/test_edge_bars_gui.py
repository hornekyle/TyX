"""Verify collapsed edge panels preserve their layout and contents.

Tool panels collapse into themed edge tabs without losing layout or
content.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tests.ui.test_gui import app,set_document,pytestmark
from tyx.settings.preferences import Preferences


def test_edge_tabs_collapse_and_restore_panel_and_reclaim_width(app: Application) -> None:
	"""Verify edge tabs collapse and restore panel and reclaim width.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update()
	host=app.dock_host;panel=host.panels['references'];button=host.edge_buttons['references']
	width=host.center.winfo_width();size=host.sizes['left']
	button.activate();app.update()
	assert panel.position=='hidden' and panel.last_edge=='left'
	assert host.bars['left'].winfo_ismapped() and not host.edges['left'].winfo_ismapped()
	assert host.center.winfo_width()>width+100
	assert button.winfo_width()<50 and button.winfo_height()>button.winfo_width()
	button.activate();app.update()
	assert panel.position=='left' and panel.winfo_ismapped()
	assert host.sizes['left']==size and host.center.winfo_width()==width
	assert host.edge_buttons['references'] is button


def test_moved_hidden_panel_restores_its_edge_and_persists(app: Application) -> None:
	"""Verify moved hidden panel restores its edge and persists.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	panel=app.dock_host.panels['outline']
	for edge in ('left','top','right','bottom'):
		panel.dock(edge);panel.toggle();app.update()
		button=app.dock_host.edge_buttons['outline']
		assert button.edge==edge and panel.position=='hidden'
		prefs=Preferences(app.preferences.path)
		assert prefs.docks['outline']=='hidden' and prefs.dock_edges['outline']==edge
		app.show_panel('outline');app.update()
		assert panel.position==edge
		if edge in ('top','bottom'):assert button.winfo_width()>button.winfo_height()


def test_float_removes_tab_and_close_restores_it_without_losing_content(app: Application) -> None:
	"""Verify float removes tab and close restores it without losing content.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update()
	panel=app.build_panel
	panel.dock('right');panel.set_output('Retained output')
	panel.dock('floating');app.update()
	assert 'build_output' not in app.dock_host.edge_buttons
	panel.dock('hidden');app.update()
	button=app.dock_host.edge_buttons['build_output']
	assert button.edge=='right'
	button.activate();app.update()
	assert panel.position=='right' and 'Retained output' in panel.text.get('1.0','end')


def test_find_border_tab_and_keyboard_and_typing_do_not_rebuild_tabs(app: Application) -> None:
	"""Verify find border tab and keyboard and typing do not rebuild tabs.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Text')
	host=app.dock_host;button=host.edge_buttons['find_replace']
	button.activate();app.update()
	assert app.find_panel.position=='bottom' and app.find_panel.target is app.active_view
	app.find_panel.query.set('Text')
	button.activate();app.update()
	assert app.find_panel.position=='hidden' and app.find_panel.query.get()=='Text'
	button.focus_force();app.update();button.event_generate('<Return>');app.update()
	assert app.find_panel.position=='bottom'
	tabs=dict(host.edge_buttons)
	app.editor.insert('end-1c',' more');app.update()
	assert host.edge_buttons==tabs and app.find_panel.query.get()=='Text'


def test_edge_tab_theme_font_updates_and_focus_survives_hiding(app: Application) -> None:
	"""Verify edge tab theme font updates and focus survives hiding.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.style.theme_use('KDE Plasma');app.update()
	button=app.dock_host.edge_buttons['references']
	before=button.winfo_reqwidth()
	app.kde_theme.ui_font.configure(size=22)
	app.kde_theme.schedule_layout();app.update()
	assert button.winfo_reqwidth()>before
	button.focus_force();app.update();button.event_generate('<space>');app.update()
	assert app.dock_host.panels['references'].position=='hidden'
