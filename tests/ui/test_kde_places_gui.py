"""Plasma favorites in Open, Save and folder dialogs, without view disruption."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


import pytest
from tests.ui.test_gui import app,wait_for,pytestmark
from tests.platform.test_kde_places import bookmark
from tyx.ui.dialogs.files import FileDialog


@pytest.mark.parametrize('options',[{}, {'save':True}, {'directory':True}])
def test_favorites_load_navigate_and_refresh_without_resetting_selection(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch,options: Any) -> None:
	"""Verify favorites load navigate and refresh without resetting selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	options : object
		Additional configuration options for the underlying API.
	"""
	data=tmp_path/'data';data.mkdir();favorite=tmp_path/'Research Δ';favorite.mkdir()
	second=tmp_path/'More';second.mkdir()
	monkeypatch.setenv('XDG_DATA_HOME',str(data))
	bookmarks=data/'user-places.xbel';bookmarks.write_text('<xbel>'+bookmark(favorite,'Research favorite')+bookmark(tmp_path,'My document folder')+'</xbel>')
	dialog=FileDialog(app,initialdir=tmp_path,**options)
	try:
		wait_for(app,lambda:dialog.places_future is None and not dialog.busy)
		rows=dialog.places.get_children();assert dialog.places.item(rows[0],'text')=='Research favorite'
		assert sum(path==tmp_path for path in dialog.place_paths.values())==1
		row=next(row for row,path in dialog.place_paths.items() if path==favorite)
		dialog.places.selection_set(row);dialog.choose_place();wait_for(app,lambda:not dialog.busy)
		assert dialog.directory==favorite
		files=dialog.tree.get_children();history=list(dialog.history)
		bookmarks.write_text('<xbel>'+bookmark(favorite,'Renamed favorite')+bookmark(second,'New favorite')+'</xbel>')
		dialog.refresh_places();wait_for(app,lambda:dialog.places_future is None)
		assert dialog.places.selection()==(row,) and dialog.places.item(row,'text')=='Renamed favorite'
		assert dialog.history==history and dialog.tree.get_children()==files
		assert second in dialog.place_paths.values()
	finally:dialog.destroy()


def test_cancel_while_places_are_loading_is_safe(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify cancel while places are loading is safe.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setenv('XDG_DATA_HOME',str(tmp_path))
	dialog=FileDialog(app,initialdir=tmp_path);dialog.destroy();app.update()
