"""Verify pane-specific split controls and shared icons.

Compact per-pane split controls target their own view and retain shared
icons.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


from tests.ui.test_gui import app,set_document,pytestmark
from tyx.ui.workspace.layout import Split


def test_split_buttons_work_on_single_pane_and_keep_controls_small(app: Application) -> None:
	"""Verify split buttons work on single pane and keep controls small.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'First')
	first=app.active_view;app.update()
	assert not first.split_horizontal_control.instate(['disabled'])
	assert not first.split_vertical_control.instate(['disabled'])
	assert first.split_horizontal_control.winfo_reqheight()==first.swap_control.winfo_reqheight()
	assert first.split_vertical_control.winfo_reqheight()==first.swap_control.winfo_reqheight()
	first.split_horizontal_control.invoke();app.update()
	assert app.workspace.tree.orient=='vertical'
	second=app.active_view
	assert second.document is first.document
	assert str(first.split_horizontal_control.cget('image'))==str(second.split_horizontal_control.cget('image'))
	assert str(first.split_vertical_control.cget('image'))!=str(first.split_horizontal_control.cget('image'))


def test_split_button_targets_inactive_pane_and_supports_nested_splits(app: Application,tmp_path: Path) -> None:
	"""Verify split button targets inactive pane and supports nested splits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	app.deiconify();set_document(app,'First');first=app.active_view;owner=app.active_tab
	app.workspace.split('horizontal')
	path=tmp_path/'second.typ';path.write_text('Second');second_owner=app.open_path(path);app.update()
	right=app.active_view
	first.split_horizontal_control.invoke();app.update()
	assert isinstance(app.workspace.tree.first,Split) and app.workspace.tree.first.orient=='vertical'
	assert app.workspace.tree.second.view is right and right.document.text=='Second'
	assert app.active_tab is owner
	app.active_view.split_vertical_control.invoke();app.update()
	assert len(list(app.workspace.leaves()))==4
	assert app.workspace.active.parent.orient=='horizontal'
	assert app.tabs==[owner,second_owner]
