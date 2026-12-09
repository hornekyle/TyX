"""Help outline/link interaction and tab-strip visibility across Tk themes."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tests.ui.test_gui import app, pytestmark


def test_help_tree_links_anchors_and_history(app: Application) -> None:
	"""Verify help tree links anchors and history.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	window = app.help()
	app.update()
	assert len(window.page_nodes) >= 10
	window.follow('settings.md#keyboard-shortcuts')
	app.update()
	assert window.current_page == 'settings.md'
	assert 'keyboard-shortcuts' in window.anchors
	selected = window.tree.selection()[0]
	assert window.node_targets[selected] == ('settings.md', 'keyboard-shortcuts')
	window.back(); app.update()
	assert window.current_page == 'instructions.md'
	window.forward(); app.update()
	assert window.current_page == 'settings.md'
	window.follow('editing/spelling.md#excluded-source'); app.update()
	assert window.current_page == 'editing/spelling.md'
	assert window.text.cget('state') == 'disabled'
	assert '700 ms' in window.text.get('1.0','end')
	node = window.page_nodes['editing/equations.md']
	window.tree.selection_set(node); app.update()
	assert window.current_page == 'editing/equations.md'
	window.destroy()


def test_single_document_tab_strip_restores_and_survives_themes(app: Application) -> None:
	"""Verify single document tab strip restores and survives themes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify(); app.update()
	assert app.notebook.cget('style') == 'SingleDocument.FileTabs.TNotebook'
	assert app.active_tab.frame.winfo_y() < 8
	original = app.active_tab
	app.new(); app.update()
	assert app.notebook.cget('style') == 'FileTabs.TNotebook'
	assert app.active_tab.frame.winfo_y() > 10
	app.close_tab(); app.update()
	assert app.active_tab is original
	assert app.active_tab.frame.winfo_y() < 8
	for theme in app.style.theme_names():
		app.style.theme_use(theme); app.update()
		assert app.notebook.cget('style') == 'SingleDocument.FileTabs.TNotebook'
		assert app.active_tab.frame.winfo_y() < 8
		app.new(); app.update()
		assert app.notebook.cget('style') == 'FileTabs.TNotebook'
		app.close_tab(); app.update()
		assert app.active_tab.frame.winfo_y() < 8
