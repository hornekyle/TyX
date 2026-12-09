"""Shortcut filtering preserves edits and keeps selection on visible rows."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tests.ui.test_gui import app,pytestmark
from tyx.ui.shortcuts import ACTIONS, DEFAULTS
from tyx.settings.preferences import Preferences


def test_search_names_keys_and_no_results(app: Application) -> None:
	"""Verify search names keys and no results.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Keyboard shortcuts')
	assert len(dialog.shortcut_tree.get_children())==len(ACTIONS)
	dialog.shortcut_search.set('OUTLINE')
	assert dialog.shortcut_tree.get_children()==('outline_panel',)
	dialog.shortcut_search.set('F4')
	assert dialog.shortcut_tree.get_children()==('build_panel',)
	dialog.shortcut_search.set('Ctrl+s')
	assert 'save' in dialog.shortcut_tree.get_children()
	dialog.shortcut_search.set('no such keybinding')
	assert dialog.shortcut_tree.get_children()==()
	assert dialog.shortcut_count.cget('text')=='No matching shortcuts'
	dialog.shortcut_search.set('')
	assert dialog.shortcut_tree.get_children()==tuple(ACTIONS)
	dialog.destroy()


def test_filter_keeps_unsaved_edits_and_removes_hidden_selection(app: Application) -> None:
	"""Verify filter keeps unsaved edits and removes hidden selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Keyboard shortcuts')
	dialog.shortcut_search.set('outline')
	dialog.shortcut_tree.selection_set('outline_panel')
	dialog.shortcut_entry.set('<F7>');dialog.set_shortcut()
	dialog.shortcut_search.set('F7')
	assert dialog.shortcut_tree.get_children()==('outline_panel',)
	dialog.shortcut_search.set('build')
	assert not dialog.shortcut_tree.selection() and dialog.shortcut_entry.get()==''
	assert dialog.shortcut_values['outline_panel']=='<F7>'
	assert dialog.apply(True)
	assert Preferences(app.preferences.path).shortcuts['outline_panel']=='<F7>'


def test_reset_defaults_refilters_assigned_keys(app: Application) -> None:
	"""Verify reset defaults refilters assigned keys.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Keyboard shortcuts')
	dialog.shortcut_tree.selection_set('outline_panel')
	dialog.shortcut_entry.set('<F7>');dialog.set_shortcut();dialog.shortcut_search.set('F7')
	assert dialog.shortcut_tree.get_children()==('outline_panel',)
	dialog.reset_shortcuts()
	assert dialog.shortcut_tree.get_children()==()
	dialog.shortcut_search.set('F8')
	assert dialog.shortcut_tree.get_children()==('outline_panel',)
	assert dialog.shortcut_values==DEFAULTS
	dialog.destroy()
