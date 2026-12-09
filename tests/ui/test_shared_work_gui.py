"""Split panes share rendering and decoding with independent local state."""
from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
from weakref import ref
import gc
import pytest
from PIL import Image
from tests.ui.test_gui import app,wait_for,set_document,pytestmark
from tests.services.test_pdf import make_pdf
from tests.services.test_images import make_image
from tyx.ui.shared_images import SharedImages

if TYPE_CHECKING:
	from tyx.ui.app import Application


@pytest.mark.parametrize('kind',['pdf','png','svg'])
def test_split_viewers_share_decoded_tiles_and_invalidate_reload(app: Application,tmp_path: Path,kind: str) -> None:
	"""Verify split viewers share decoded tiles and invalidate reload.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	path=tmp_path/('shared.'+kind)
	if kind=='pdf':make_pdf(path,1)
	elif kind=='png':make_image(path,(320,240))
	else:path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240"><rect width="320" height="240" fill="red"/></svg>')
	app.deiconify();tab=app.open_path(path)
	first=tab.pdf_pane if kind=='pdf' else tab.image_pane
	first.set_zoom(100);first.relayout()
	wait_for(app,lambda:bool(first.photos))
	app.workspace.split('horizontal');app.update()
	second=app.active_view.pdf_pane if kind=='pdf' else app.active_view.image_pane
	second.set_zoom(100);second.relayout()
	wait_for(app,lambda:bool(set(first.photos)&set(second.photos)))
	common=set(first.photos)&set(second.photos)
	assert first.service is second.service
	assert all(first.photos[key] is second.photos[key] for key in common)
	old=dict(first.photos);version=first.service.version
	first.service.reload()
	wait_for(app,lambda:first.service.version>version and first.version==second.version==first.service.version)
	wait_for(app,lambda:bool(set(first.photos)&set(second.photos)))
	assert all(first.photos[key] is second.photos[key] and first.photos[key] is not old.get(key) for key in set(first.photos)&set(second.photos))
	app.workspace.close_view(app.active_view);app.update()
	assert not first.service.closed


def test_markdown_split_reuses_thumbnail_and_index(app: Application,tmp_path: Path) -> None:
	"""Verify markdown split reuses thumbnail and index.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	make_image(tmp_path/'picture.png',(320,240))
	path=tmp_path/'shared.md';path.write_text('Text **bold**\n\n![Picture](picture.png)\n')
	app.deiconify();app.open_path(path);first=app.editor
	wait_for(app,lambda:bool(first.image_cache))
	app.workspace.split('horizontal');app.update();second=app.editor
	wait_for(app,lambda:bool(second.image_cache))
	assert first.app.document.index is second.app.document.index
	assert next(iter(first.image_cache.values())) is next(iter(second.image_cache.values()))


def test_equations_and_block_previews_share_images_and_fragment_indexes(app: Application) -> None:
	"""Verify equations and block previews share images and fragment indexes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'A $x$\n#figure(caption:[*Caption*])[#rect(width:20pt,height:10pt)]')
	first=app.editor
	wait_for(app,lambda:all(binding.populated for session in app.render_sessions() for binding in session.preview_bindings))
	app.workspace.split('vertical');app.update();second=app.editor
	wait_for(app,lambda:all(binding.populated for session in app.render_sessions() for binding in session.preview_bindings))
	assert first.equation_widgets[0].render_request is second.equation_widgets[0].render_request
	assert first.equation_widgets[0].preview_binding.widget._equation_photo is second.equation_widgets[0].preview_binding.widget._equation_photo
	left,right=first.figure_widgets[0],second.figure_widgets[0]
	assert left.upper.document.index is right.upper.document.index
	assert left.lower.render_request is right.lower.render_request
	assert left.lower.picture._equation_photo is right.lower.picture._equation_photo


def test_shared_images_bounds_owner_cleanup_and_generation(app: Application) -> None:
	"""Verify shared images bounds owner cleanup and generation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	class Owner:pass
	owner=Owner();cache=SharedImages(app);cache.MAX_IMAGES=2;cache.MAX_BYTES=32
	calls=[]
	def load() -> Image.Image:
		"""Load the shared work GUI.

		Returns
		-------
		Image.Image
			Fixture or simulated result consumed by the test.
		"""
		calls.append(True);return Image.new('RGBA',(2,2),'red')
	first=cache.image(owner,0,load)
	assert cache.image(owner,0,load) is first and len(calls)==1
	cache.image(owner,1,load);cache.image(owner,2,load)
	assert len(cache.entries)==2 and cache.nbytes==32
	assert cache.get(owner,0).photo is first.photo  # Still visible after LRU eviction.
	cache.advance(owner,1);assert not cache.entries
	cache.image(owner,0,load);cache.advance(owner,1);assert cache.entries
	weak=ref(owner);del owner;gc.collect();cache.prune()
	assert weak() is None and not cache.entries and cache.nbytes==0
	cache.clear()
