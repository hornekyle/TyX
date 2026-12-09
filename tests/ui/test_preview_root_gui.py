"""Build and preview settings have independent browse/apply behavior."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,wait_for,pytestmark
from tyx.core.document import Document
from tyx.ui.dialogs import preferences as preferences_dialog
from tyx.settings.preferences import Preferences


def test_open_document_resolves_sibling_assets_within_selected_project_root(app: Application,tmp_path: Path) -> None:
	"""Verify open document resolves sibling assets within selected project root.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	project=tmp_path/'Project';notes=project/'Notes';assets=project/'Assets';modules=project/'Modules'
	for folder in (notes,assets,modules):folder.mkdir(parents=True)
	Image.new('RGB',(20,10),'blue').save(assets/'plot.png')
	(modules/'drawing.typ').write_text('#let plot = table(columns:1,[Imported table])')
	path=notes/'main.typ'
	path.write_text('#import "../Modules/drawing.typ": plot\n#figure(caption:[Sibling folders])['
		'#plot #image("../Assets/plot.png") #image("/Assets/plot.png")] <fig>')
	app.preferences.save(preview_root=str(project),build_directory='unrelated-build-folder')
	app.open_path(path);app.update()
	block=app.editor.figure_widgets[0]
	assert block.render_request.root==str(project)
	assert block.render_request.source_directory==str(notes)
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image,block.lower.error_label.cget('text')
	assert not block.lower.failed and not block.lower.error_label.winfo_manager()
	assert not app.document.dirty and app.document.text==path.read_text()


def test_preview_root_browse_persistence_and_rerender(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify preview root browse persistence and rerender.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	first=tmp_path/'Project';second=tmp_path
	notes=first/'Notes';notes.mkdir(parents=True)
	for folder,size in ((first,10),(second,30)):
		folder.mkdir(exist_ok=True);(folder/'shape.typ').write_text(f'#let shape = rect(width:20pt,height:{size}pt)')
	app.preferences.save(build_directory='missing-build-folder',preview_root='..')
	app.document=Document('#import "/shape.typ": shape\n#figure(caption:[])[#shape]',notes/'main.typ')
	app.changed(0);app.update()
	block=app.editor.figure_widgets[0]
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image and block.render_request.root==str(first)
	image=block.lower.picture.cget('image');key=block.preview_binding.key
	dialog=app.show_preferences('Build')
	assert dialog.preview_root.get()=='..'
	assert any(widget.winfo_class()=='TLabel' and widget.cget('text')=='Root directory (native builds and previews)'
		for widget in dialog.pages['Build'].winfo_children())
	calls=[]
	monkeypatch.setattr(preferences_dialog.file_dialogs,'askdirectory',lambda **kwargs:(calls.append(kwargs) or str(second)))
	dialog.choose_directory(dialog.preview_root,'Preview root directory')
	assert calls[0]['initialdir']==first and dialog.preview_root.get()==str(second)
	assert dialog.directory.get()=='missing-build-folder'
	assert dialog.apply(True)
	assert block.render_request.root==str(second) and block.preview_binding.key!=key
	assert block.lower.picture.cget('image')==image
	wait_for(app,lambda:block.preview_binding.populated)
	assert block.lower.has_image and not block.lower.failed
	loaded=Preferences(app.preferences.path)
	assert loaded.preview_root==str(second) and loaded.build_directory=='missing-build-folder'


def test_build_only_changes_do_not_invalidate_figure_preview(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify build only changes do not invalidate figure preview.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	calls=[]
	monkeypatch.setattr(app,'refresh_figure_previews',lambda:calls.append(True))
	dialog=app.show_preferences('Build')
	original=dialog.preview_root.get()
	dialog.directory.set(str(tmp_path/'build'))
	assert dialog.apply() and not calls
	assert app.preferences.preview_root==original
	dialog.preview_root.set(str(tmp_path/'preview'))
	assert dialog.apply() and calls==[True]
	assert app.preferences.build_directory==str(tmp_path/'build')
	dialog.destroy()
