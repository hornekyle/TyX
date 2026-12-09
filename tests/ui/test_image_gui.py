"""Image tabs, local controls, archive membership and external updates."""
from __future__ import annotations
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING
import pytest
from tests.ui.test_gui import app,wait_for,pytestmark
from tests.services.test_images import make_image
from tests.services.test_typz import make_archive

if TYPE_CHECKING:
	from tyx.ui.app import Application


@pytest.mark.parametrize('suffix',['png','svg'])
def test_image_tabs_are_read_only_and_use_native_pixel_zoom(app: Application,tmp_path: Path,suffix: str) -> None:
	"""Verify image tabs are read only and use native pixel zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	suffix : str
		Trailing content or identifier suffix retained by the operation.
	"""
	path=tmp_path/('image.'+suffix)
	if suffix=='svg':path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240"><rect width="320" height="240" fill="red"/></svg>')
	else:make_image(path,(320,240))
	before=path.read_bytes();app.deiconify();tab=app.open_path(path);pane=tab.image_pane
	wait_for(app,lambda:bool(pane.photos))
	assert tab.document.read_only and tab.session.file_type=='image' and app.open_path(path) is tab
	assert not app.project_documents and not app.dock_host.panels['outline'].locations
	assert 'disabled' in app.toolbar_buttons['Save'].state()
	app.insert_text('forbidden');app.insert_equation();assert not tab.document.text
	assert app.save() and not app.save_as() and path.read_bytes()==before
	pane.set_zoom(100);pane.relayout();assert pane.layout.pages[0].width==320 and pane.layout.pages[0].height==240 and tab.zoom==100
	assert pane.reload_button.master is pane.controls and pane.controls.master is tab.control_slot.content
	assert not hasattr(pane,'continuous_button') and not hasattr(pane,'page_entry')
	assert '320 × 240 px' in pane.count.cget('text')


def test_image_split_zoom_is_local_and_ctrl_wheel_debounces(app: Application,tmp_path: Path) -> None:
	"""Verify image split zoom is local and ctrl wheel debounces.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'image.png';make_image(path,(1600,1200));app.deiconify();tab=app.open_path(path);first=tab.image_pane
	wait_for(app,lambda:bool(first.photos));first.set_zoom(100);first.relayout()
	app.workspace.split('horizontal');app.update();second=app.active_view.image_pane
	wait_for(app,lambda:bool(second.photos));second.set_zoom(50);second.relayout()
	assert first.service is second.service and first.view.zoom==100 and second.view.zoom==50
	second.wheel(SimpleNamespace(state=4,delta=120));app.update()
	assert second.zooming and second.percent==60 and not second.photos and not second.visible_tiles
	assert first.view.zoom==100
	wait_for(app,lambda:not second.zooming and bool(second.photos))
	assert second.view.zoom==60


def test_image_external_update_and_invalid_replacement_preserve_last_view(app: Application,tmp_path: Path) -> None:
	"""Verify image external update and invalid replacement preserve last view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'image.png';make_image(path,(80,60));app.deiconify();tab=app.open_path(path);pane=tab.image_pane
	wait_for(app,lambda:bool(pane.photos));pane.set_zoom(100);pane.relayout();version=pane.service.version
	path.write_bytes(b'invalid image');pane.service.reload()
	wait_for(app,lambda:bool(pane.service.error))
	assert pane.service.info.sizes==((80.0,60.0),) and pane.service.version==version
	replacement=tmp_path/'new.png';make_image(replacement,(100,70),'blue');replacement.replace(path)
	wait_for(app,lambda:pane.service.version>version and bool(pane.photos))
	assert pane.service.info.sizes==((100.0,70.0),) and not pane.service.error and pane.view.zoom==100


def test_archive_image_opens_as_normal_viewer_tab(app: Application,tmp_path: Path) -> None:
	"""Verify archive image opens as normal viewer tab.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	asset=tmp_path/'image.png';make_image(asset,(80,60));path=tmp_path/'sample.typz'
	values=make_archive(path);values['assets/image.png']=asset.read_bytes();make_archive(path,members=values)
	app.deiconify();app.open_path(path);wait_for(app,lambda:app.active_tab.session.archive is not None)
	project=app.active_tab.session.archive
	tab=app.files.archives.open_member(project,'assets/image.png')
	assert tab.session.file_type=='image' and tab.session.archive is project
	wait_for(app,lambda:bool(tab.image_pane.photos))
	assert project.path.name in tab.session.display_name
	app.files.archives.close_project(project);assert not project.root.exists()
