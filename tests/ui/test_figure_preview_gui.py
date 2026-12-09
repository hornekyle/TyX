"""Figure previews are clickable, stable, and fall back to source on errors."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from pathlib import Path
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.core.document import Document
from tyx.services.rendering import Result


def ready(app: Application, block: Any) -> Any:
	"""Wait for the folded figure body preview to finish rendering.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	block : object
		Indexed figure or command whose content is being processed.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	wait_for(app, lambda: block.preview_binding.populated)
	return block.lower


def test_background_body_image_clicks_into_existing_editor(app: Application,tmp_path: Path) -> None:
	"""Verify background body image clicks into existing editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	app.deiconify()
	app.document=Document('#figure(caption:[Visible caption])[#table(columns:2,[A],[B])] <tab>',tmp_path/'main.typ')
	app.changed(0);app.update()
	block=app.editor.figure_widgets[0]
	preview=ready(app,block)
	assert preview.has_image and preview.picture.cget('image')
	assert not preview.error_label.winfo_manager() and not preview.source_frame.winfo_manager()
	assert block.upper.document.text == 'Visible caption'
	assert app.render_result(block.preview_binding.key).png.startswith(b'\x89PNG')
	preview.picture.event_generate('<Button-1>');app.update()
	assert app.draft is not None and app.draft.body.document.text == '#table(columns:2,[A],[B])'
	assert app.draft.label.get() == 'tab'
	app.draft.cancel()
	assert not app.document.dirty


def test_body_errors_show_short_gray_message_under_source(app: Application) -> None:
	"""Verify body errors show short gray message under source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption])[#missing_figure_function()]')
	block=app.editor.figure_widgets[0];preview=ready(app,block)
	assert preview.failed and not preview.has_image
	assert preview.source_frame.winfo_manager() and preview.error_label.winfo_manager()
	assert preview.error_label.cget('foreground') == '#808080'
	assert 0 < len(preview.error_label.cget('text')) <= 180
	assert '\n' not in preview.error_label.cget('text')
	assert 'missing_figure_function' in preview.error_label.cget('text')
	assert not app.document.dirty


def test_prose_typing_preserves_native_image_and_request(app: Application) -> None:
	"""Verify prose typing preserves native image and request.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Before\n#figure(caption:[Caption])[#rect(width:20pt,height:10pt)]\nAfter')
	block=app.editor.figure_widgets[0];preview=ready(app,block)
	key=block.preview_binding.key;image=preview.picture.cget('image');photo=preview.picture._equation_photo
	for value in (' more', ' prose', '!'):
		app.editor.insert('1.0',value);app.update()
		assert app.editor.figure_widgets[0] is block and block.preview_binding.key == key and block.preview_binding.populated
		assert preview.picture.cget('image') == image and preview.picture._equation_photo is photo


def test_preview_root_change_keeps_previous_image_until_error_then_recovers(app: Application,tmp_path: Path) -> None:
	"""Verify preview root change keeps previous image until error then recovers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	good=tmp_path/'good';good.mkdir();bad=tmp_path/'missing'
	(good/'helper.typ').write_text('#let body = rect(width:10pt,height:10pt)')
	app.preferences.preview_root=str(good)
	set_document(app,'#import "helper.typ": body\n#figure(caption:[Caption])[#body]')
	block=app.editor.figure_widgets[0];preview=ready(app,block)
	assert preview.has_image
	image=preview.picture.cget('image')
	app.preferences.preview_root=str(bad);app.refresh_figure_previews()
	assert preview.picture.cget('image') == image
	wait_for(app,lambda: block.preview_binding.populated and preview.failed)
	assert preview.picture.cget('image') == image and preview.error_label.winfo_manager()
	app.preferences.preview_root=str(good);app.refresh_figure_previews()
	wait_for(app,lambda: block.preview_binding.populated and not preview.failed)
	assert preview.has_image and not preview.error_label.winfo_manager()


def test_preceding_import_edit_invalidates_figure_only(app: Application,tmp_path: Path) -> None:
	"""Verify preceding import edit invalidates figure only.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path/'one.typ').write_text('#let shape = rect(width:10pt,height:10pt)')
	(tmp_path/'two.typ').write_text('#let shape = rect(width:30pt,height:30pt)')
	app.preferences.preview_root=str(tmp_path)
	set_document(app,'#import "one.typ": shape\n#figure(caption:[])[#shape]\n$x$')
	block=app.editor.figure_widgets[0];ready(app,block)
	key=block.preview_binding.key;equation=app.editor.equation_widgets[0]
	start=app.document.text.index('one.typ')
	app.editor.replace(app.editor.widget_index(start),app.editor.widget_index(start+7),'two.typ')
	app.update()
	assert app.editor.figure_widgets[0] is block and block.preview_binding.key != key
	assert app.editor.equation_widgets[0] is equation
	assert 'two.typ' in block.render_request.context and 'one.typ' not in block.render_request.context
	ready(app,block)
	assert block.lower.has_image


def test_zoom_requests_native_figure_size_and_bad_png_is_contained(app: Application) -> None:
	"""Verify zoom requests native figure size and bad PNG is contained.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[])[#rect(width:20pt,height:10pt)]')
	block=app.editor.figure_widgets[0];preview=ready(app,block)
	old=block.preview_binding.key;image=preview.picture.cget('image')
	app.set_zoom(150)
	assert block.render_request.zoom == 150 and block.preview_binding.key != old
	ready(app,block)
	assert preview.has_image
	preview.show_result(Result('broken',png=b'not an image'))
	assert preview.has_image and preview.error_label.winfo_manager()
	assert preview.picture.cget('image')
