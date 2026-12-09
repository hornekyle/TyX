"""Late preview images must resize already-visible native text windows."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from io import BytesIO
from PIL import Image
from tests.ui.test_gui import app,set_document,pytestmark
from tyx.services.rendering import Result


def png(height: int) -> Any:
	"""Return the PNG for the figure geometry GUI.

	Parameters
	----------
	height : int
		Available or requested vertical extent.

	Returns
	-------
	object
		The PNG for the figure geometry GUI.
	"""
	buffer=BytesIO();Image.new('RGB',(180,height),'blue').save(buffer,format='PNG')
	return buffer.getvalue()


def visible_pending_figure(app: Application,monkeypatch: pytest.MonkeyPatch,body: str='#rect()') -> Any:
	"""Return the visible pending figure for the figure geometry GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	body : str, optional
		Body content or syntax node being processed.

	Returns
	-------
	object
		The visible pending figure for the figure geometry GUI.
	"""
	monkeypatch.setattr(app.renderer,'request',lambda requests:None)
	app.deiconify();app.geometry('900x800')
	set_document(app,'#figure(caption:[Caption])['+body+']\nAfter the figure')
	block=app.editor.figure_widgets[0]
	app.update()
	assert block.winfo_ismapped() and not block.lower.has_image
	return block


def assert_body_fits(block: Any) -> None:
	"""Return the assert body fits for the figure geometry GUI.

	Parameters
	----------
	block : object
		Indexed figure or command whose content is being processed.
	"""
	preview=block.lower
	assert preview.picture.winfo_height()==preview.picture.winfo_reqheight()
	needed=preview.picture.winfo_reqheight()
	if preview.error_label.winfo_manager():needed+=preview.error_label.winfo_reqheight()
	assert preview.container.winfo_height()>=needed
	assert block.winfo_height()>=block.indicator.winfo_reqheight()+block.upper.container.winfo_reqheight()+needed+5


def test_visible_figure_expands_after_delayed_image_delivery(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify visible figure expands after delayed image delivery.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	block=visible_pending_figure(app,monkeypatch)
	before=block.winfo_height()
	block.lower.show_result(Result(block.preview_binding.key,png=png(240)))
	app.update()
	assert_body_fits(block)
	assert block.winfo_height()>before+150
	assert block.lower.picture.winfo_rooty()+block.lower.picture.winfo_height()<=block.winfo_rooty()+block.winfo_height()


def test_replacement_images_and_error_rows_resize_without_window_resizing(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify replacement images and error rows resize without window resizing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	block=visible_pending_figure(app,monkeypatch)
	for height in (220,60,180):
		block.lower.show_result(Result('size-'+str(height),png=png(height)))
		app.update();assert_body_fits(block)
		assert block.lower.container.winfo_reqheight()==block.lower.picture.winfo_reqheight()
	before=block.winfo_height()
	block.lower.show_result(Result('error',error='A short preview error'))
	app.update();assert_body_fits(block)
	assert block.winfo_height()>before
	block.lower.show_result(Result('recovered',png=png(40)))
	app.update();assert_body_fits(block)
	assert not block.lower.error_label.winfo_manager()
	assert block.lower.container.winfo_reqheight()==block.lower.picture.winfo_reqheight()
