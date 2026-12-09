"""Editable Markdown tabs reuse source editing without Typst interpretation."""
from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
from tkinter import font
from tests.ui.test_gui import app, wait_for, pytestmark
from tyx.core.markdown.document import MarkdownDocument
from tyx.core.syntax import Index
from tyx.ui.markdown.editor import MarkdownText

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


SOURCE='# Heading\n\n**bold** *italic* [label](https://example.test)\n- List item\n\n```typst\n#figure(caption: [C])[B] $x$ @ref\n```\n'


def test_markdown_opens_with_styles_outline_and_no_typst_objects(app: Application,tmp_path: Path) -> None:
	"""Verify markdown opens with styles outline and no Typst objects.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'notes.MD';path.write_text(SOURCE)
	app.deiconify();tab=app.open_path(path)
	assert isinstance(app.document,MarkdownDocument) and isinstance(app.editor,MarkdownText)
	assert app.editor.get('1.0','end-1c')==SOURCE
	assert not app.editor.equation_widgets and not app.editor.figure_widgets and not app.document.index.commands
	assert 'markup_text_1_0' in app.editor.tag_names(app.editor.widget_index(SOURCE.index('bold')))
	assert 'markup_text_0_1' in app.editor.tag_names(app.editor.widget_index(SOURCE.index('italic')))
	assert font.Font(root=app,font=app.editor.tag_cget('raw_block','font')).actual()['family']==tab.fonts['raw'].actual()['family']
	assert len(app.document.index.headings)==1
	assert 'disabled' in app.toolbar_buttons['Equation'].state() and 'disabled' in app.toolbar_buttons['Reference'].state()
	before=app.document.text;app.insert_equation();assert app.document.text==before
	assert app.renderer.pool is None and app.open_path(path) is tab


def test_markdown_edit_split_paste_undo_and_save_preserve_source(app: Application,tmp_path: Path) -> None:
	"""Verify markdown edit split paste undo and save preserve source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'notes.md';path.write_text('# Start\nHello 😀 world\n')
	app.deiconify();tab=app.open_path(path);first=app.editor
	app.workspace.split('horizontal');app.update();second=app.editor
	assert isinstance(second,MarkdownText) and first is not second
	second.insert(second.widget_index(app.document.text.index('world')),'new ')
	assert first.get('1.0','end-1c')==second.get('1.0','end-1c')==app.document.text
	for offset in range(len(app.document.text)+1):assert second.source_offset(second.widget_index(offset))==offset
	app.undo();assert 'new ' not in app.document.text
	app.redo();assert 'new ' in app.document.text
	a=app.document.text.index('Hello');second.tag_add('sel',second.widget_index(a),second.widget_index(a+5))
	app.clipboard_clear();app.clipboard_append('Goodbye');second.paste()
	assert 'Goodbye 😀 new world' in app.document.text
	assert app.save() and path.read_text()==app.document.text
	assert tab.session.file_type=='markdown'


def test_markdown_view_controls_and_save_as_use_markdown(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify markdown view controls and save as use markdown.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.dialogs import files
	path=tmp_path/'notes.md';path.write_text('')
	tab=app.open_path(path)
	assert [child.cget('text') for child in tab.type_controls.winfo_children()]==['Source view']
	app.editor.insert('1.0','text')
	app.active_view.insert_heading();assert '# Heading' in app.document.text
	app.active_view.insert_table();assert '| --- | --- |' in app.document.text and '#table' not in app.document.text
	options={};path=tmp_path/'saved.md'
	def choose(**kwargs: object) -> str:
		"""Choose the markdown GUI.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		str
			Fixture or simulated result consumed by the test.
		"""
		options.update(kwargs);return str(path)
	monkeypatch.setattr(files,'asksaveasfilename',choose)
	assert app.save_as() and options['defaultextension']=='.md'
	assert path.read_text()==app.document.text


def test_markdown_external_reload_and_debounced_outline(app: Application,tmp_path: Path) -> None:
	"""Verify markdown external reload and debounced outline.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'reload.md';path.write_text('# Before\nBody\n')
	app.deiconify();tab=app.open_path(path)
	app.editor.replace('1.2','1.end','After')
	wait_for(app,lambda:app.document.index.headings[0].name=='After')
	assert app.save()
	path.write_text('# Disk version\nOther\n');app.reload_disk(tab)
	wait_for(app,lambda:app.document.text.startswith('# Disk version'))
	assert isinstance(app.document,MarkdownDocument) and isinstance(app.editor,MarkdownText)
	app.undo();assert '# After' in app.document.text


def test_markdown_typing_coalesces_analysis(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify markdown typing coalesces analysis.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'typing.md';path.write_text('# Heading\nParagraph\n')
	app.deiconify();app.open_path(path);document=app.document
	calls=[];build=document.build_index
	def analyze() -> Index:
		"""Return the analyze for the markdown GUI.

		Returns
		-------
		Index
			The analyze for the markdown GUI.
		"""
		calls.append(1);return build()
	monkeypatch.setattr(document,'build_index',analyze)
	for value in ('a','b','c'):app.editor.insert('2.2',value)
	assert not calls
	app.editor.style_source();assert calls==[1]
	assert app.editor.style_timer is None


def test_markdown_image_previews_preserve_source_mapping_and_edits(app: Application,tmp_path: Path) -> None:
	"""Verify markdown image previews preserve source mapping and edits.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	Image.new('RGB',(40,20),'red').save(tmp_path/'red image.png')
	source='Before 😀 ![red](red%20image.png) after\n![missing](absent.png)\n![again][photo]\n[photo]: <red image.png> "Title"\n`![code](absent.png)`\n'
	path=tmp_path/'images.md';path.write_text(source)
	app.deiconify();tab=app.open_path(path);editor=app.editor
	assert [child.cget('text') for child in tab.type_controls.winfo_children()]==['Source view']
	assert len(editor.image_labels)==3
	assert editor.image_labels[0].cget('image')
	assert 'Image unavailable' in editor.image_labels[1].cget('text')
	assert editor.image_labels[2].cget('image')
	for offset in range(len(source)+1):assert editor.source_offset(editor.widget_index(offset))==offset
	editor.select_all();editor.copy()
	assert app.clipboard_get()==source
	editor.tag_remove('sel','1.0','end')
	photos=tuple(editor.image_cache.values())
	editor.insert(editor.widget_index(source.index(' after')),' inserted')
	assert len(editor.image_labels)==3
	editor.style_source()
	assert app.document.text==source.replace(' after',' inserted after')
	assert any(value is photos[0] for value in editor.image_cache.values())
	app.undo();assert app.document.text==source
	assert app.save() and path.read_text()==source
	app.workspace.split('horizontal');app.update()
	assert len(app.editor.image_labels)==3


def test_markdown_source_view_is_local_and_preserves_source(app: Application,tmp_path: Path) -> None:
	"""Verify markdown source view is local and preserves source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	Image.new('RGB',(20,20),'red').save(tmp_path/'photo.png')
	source='# Heading\n**bold** ![photo](photo.png)\n'
	path=tmp_path/'notes.md';path.write_text(source)
	app.deiconify();tab=app.open_path(path);first=app.editor
	assert first.image_labels
	app.workspace.split('horizontal');app.update();second=app.active_view
	second.source_toggle.invoke();app.update()
	assert second.source_mode.get() and not tab.source_mode.get()
	assert not second.editor.image_labels and first.image_labels
	assert not second.editor.tag_ranges('heading')
	assert not second.editor.tag_ranges('markup_text_1_0')
	assert app.document.text==source and not app.document.dirty
	second.editor.insert(second.editor.widget_index(source.index('bold')),'new ')
	second.editor.style_source();assert not second.editor.image_labels
	second.source_toggle.invoke();app.update()
	assert second.editor.image_labels and second.editor.tag_ranges('heading')
	assert app.document.text==source.replace('bold','new bold')


def test_new_is_typst_and_source_controls_are_in_typst_panes(app: Application) -> None:
	"""Verify new is Typst and source controls are in Typst panes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	assert 'New Markdown' not in [item.get('label') for item in app.file_menu.items]
	assert 'Source view' not in app.toolbar_buttons
	assert not hasattr(app.files,'new_markdown')
	first=app.active_view
	assert first.source_toggle.master is first.type_controls
	first.source_toggle.invoke();app.update()
	assert first.source_mode.get()
	app.workspace.split('horizontal');app.update();second=app.active_view
	assert second.source_toggle.master is second.type_controls
	second.source_toggle.invoke();app.update()
	assert first.source_mode.get()!=second.source_mode.get()
	app.new();assert app.document.syntax=='typst'
