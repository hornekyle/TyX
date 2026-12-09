"""Verify native command-body previews retain stable source editing.

Configured commands share native figure-body previews and stable source
editing.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app, set_document, wait_for, pytestmark
from tests.ui.test_figure_geometry_gui import png, assert_body_fits
from tyx.core.document import Document
from tyx.services.rendering import Result


def command(app: Application, source: str) -> Any:
	"""Return the command for the command preview GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	source : str
		Source text or source resource consumed by the operation.

	Returns
	-------
	object
		The command for the command preview GUI.
	"""
	app.set_inline_commands(['note'])
	set_document(app, source)
	block = app.editor.command_widgets[0]
	wait_for(app, lambda: block.preview_binding.populated)
	return block


def test_body_png_preserves_arguments_label_and_click_editor(app: Application) -> None:
	"""Verify body PNG preserves arguments label and click editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source = '#note(title: "Title", fill: blue)[#table(columns:2,[A],[B])] <note-one>'
	block = command(app, source)
	assert block.lower.has_image and not block.lower.failed
	assert block.upper.document.text == 'title: "Title", fill: blue'
	assert block.render_request.equation == '#table(columns:2,[A],[B])'
	assert app.render_result(block.preview_binding.key).png.startswith(b'\x89PNG')
	assert not block.lower.source_frame.winfo_manager()
	block.lower.picture.event_generate('<Button-1>');app.update()
	assert app.draft.arguments_text.get('1.0','end-1c') == 'title: "Title", fill: blue'
	assert app.draft.body.document.text == '#table(columns:2,[A],[B])'
	assert app.draft.label.get() == 'note-one'
	app.draft.apply();app.update()
	assert app.document.text == source and not app.document.dirty
	block = app.editor.command_widgets[0]
	block.edit();app.update()
	app.draft.body.editor.replace('1.0','end-1c','#rect(width:20pt,height:15pt)')
	app.draft.apply();app.update()
	block = app.editor.command_widgets[0]
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image and block.render_request.equation == '#rect(width:20pt,height:15pt)'


def test_command_imports_and_assets_use_document_folder_inside_preview_root(app: Application,tmp_path: Path) -> None:
	"""Verify command imports and assets use document folder inside preview root.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	project=tmp_path/'Project';notes=project/'Notes';assets=project/'Assets'
	notes.mkdir(parents=True);assets.mkdir()
	(assets/'helper.typ').write_text('#let shape = rect(width:10pt,height:10pt)')
	Image.new('RGB',(24,16),'green').save(assets/'plot.png')
	app.preferences.preview_root=str(project)
	app.preferences.build_directory=str(tmp_path/'unused-build-folder')
	app.set_inline_commands(['note'])
	source = '#import "../Assets/helper.typ": shape\n#note(title:"Test")[#shape #image("../Assets/plot.png")]\n#import "missing-after.typ": *'
	app.document=Document(source,notes/'main.typ',app.inline_commands)
	app.changed(0);app.update()
	block=app.editor.command_widgets[0]
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image,block.lower.error_label.cget('text')
	assert block.render_request.root==str(project) and block.render_request.source_directory==str(notes)
	assert block.render_request.context=='#import "../Assets/helper.typ": shape'
	assert not app.document.dirty


def test_command_image_survives_prose_edits_and_import_changes_refresh_it(app: Application,tmp_path: Path) -> None:
	"""Verify command image survives prose edits and import changes refresh it.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	for name,size in (('one',10),('two',25)):
		(tmp_path/f'{name}.typ').write_text(f'#let shape = rect(width:20pt,height:{size}pt)')
	app.preferences.preview_root=str(tmp_path)
	block=command(app,'#import "one.typ": shape\nBefore\n#note()[#shape]\nAfter $x$')
	assert block.lower.has_image
	key=block.preview_binding.key;picture=block.lower.picture.cget('image');photo=block.lower.picture._equation_photo
	for value in (' more',' prose','!'):
		app.editor.insert('end-1c',value);app.update()
		assert app.editor.command_widgets[0] is block and block.preview_binding.key==key and block.preview_binding.populated
		assert block.lower.picture.cget('image')==picture and block.lower.picture._equation_photo is photo
	equation=app.editor.equation_widgets[0]
	start=app.document.text.index('one.typ')
	app.editor.replace(app.editor.widget_index(start),app.editor.widget_index(start+7),'two.typ');app.update()
	assert app.editor.command_widgets[0] is block and block.preview_binding.key!=key
	assert app.editor.equation_widgets[0] is equation
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image and 'two.typ' in block.render_request.context


def test_command_failure_keeps_recursive_source_and_gray_error(app: Application) -> None:
	"""Verify command failure keeps recursive source and gray error.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	block=command(app,'#note[Text $x$ #missing_body()]')
	preview=block.lower
	assert preview.failed and not preview.has_image
	assert preview.source_frame.winfo_manager() and preview.error_label.winfo_manager()
	assert preview.error_label.cget('foreground')=='#808080'
	assert 'missing_body' in preview.error_label.cget('text') and len(preview.error_label.cget('text'))<=180
	wait_for(app,lambda:all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	assert preview.editor.equation_widgets[0].preview_binding.widget.cget('image')
	preview.editor.edit_at_cursor();app.update()
	assert app.draft is not None and app.draft.body.document.text=='Text $x$ #missing_body()'
	app.draft.cancel()


def test_command_preview_tracks_native_zoom_palette_and_root_and_recovers(app: Application,tmp_path: Path) -> None:
	"""Verify command preview tracks native zoom palette and root and recovers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	block=command(app,'#note[Body]')
	key=block.preview_binding.key
	app.set_zoom(150)
	assert block.render_request.zoom==150 and block.preview_binding.key!=key
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image
	colors=dict(app.editor_colors,folded_background='#eef4ff',folded_foreground='#333366')
	app.apply_editor_colors(colors)
	assert block.render_request.background=='#eef4ff' and block.render_request.foreground=='#333366'
	wait_for(app,lambda:block.preview_binding.populated)
	image=block.lower.picture.cget('image')
	app.preferences.preview_root=str(tmp_path/'missing');app.refresh_figure_previews()
	wait_for(app,lambda:block.preview_binding.populated and block.lower.failed)
	assert block.lower.picture.cget('image')==image and block.lower.error_label.winfo_manager()
	app.preferences.preview_root=str(tmp_path);app.refresh_figure_previews()
	wait_for(app,lambda:block.preview_binding.populated and not block.lower.failed)
	assert not block.lower.error_label.winfo_manager()


def test_visible_command_resizes_when_delayed_image_arrives(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify visible command resizes when delayed image arrives.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setattr(app.renderer,'request',lambda requests:None)
	app.deiconify();app.set_inline_commands(['note'])
	set_document(app,'#note(title:"Test")[Body]\nAfter')
	block=app.editor.command_widgets[0]
	assert block.winfo_ismapped() and not block.lower.has_image
	for height in (240,60):
		block.lower.show_result(Result('command-'+str(height),png=png(height)))
		app.update();assert_body_fits(block)
