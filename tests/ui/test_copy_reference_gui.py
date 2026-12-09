"""Copy the clicked label/reference as Typst reference source without editing."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import pytest
from tests.ui.test_gui import app,set_document,pytestmark
from tests.ui.test_editor_menu_gui import popup,labels


@pytest.mark.parametrize('token,expected',[
	('<intro>','@intro'),('@intro','@intro'),('@missing','@missing'),
	('<σ:one>','@σ:one'),('<part.>','#ref(<part.>)'),
])
def test_copy_clicked_reference_preserves_selection_and_document(app: Application,token: Any,expected: Any) -> None:
	"""Verify copy clicked reference preserves selection and document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	token : object
		Lexical token currently being inspected or translated.
	expected : object
		Test case expected supplied to this regression check.
	"""
	source='Text '+token+' after'
	set_document(app,source)
	app.editor.tag_add('sel','1.0','1.1')
	selection=app.editor.selection();history=list(app.document.undo_stack)
	menu=popup(app,offset=source.index(token)+1)
	assert menu.entrycget('Copy as Reference','state')=='normal'
	menu.invoke('Copy as Reference')
	assert app.clipboard_get()==expected
	assert app.document.text==source and app.document.undo_stack==history
	assert app.editor.selection()==selection and not app.document.dirty


def test_labeled_equation_and_readonly_caption_offer_reference_copy(app: Application) -> None:
	"""Verify labeled equation and readonly caption offer reference copy.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='$x$ <eq-one>\n#figure(caption:[See @eq-one])[Body]'
	set_document(app,source)
	menu=popup(app,offset=source.index('<eq-one>')+1)
	menu.invoke('Copy as Reference');assert app.clipboard_get()=='@eq-one'
	caption=app.editor.figure_widgets[0].upper.editor
	menu=popup(app,caption,caption.app.document.text.index('@eq-one')+1)
	menu.invoke('Copy as Reference');assert app.clipboard_get()=='@eq-one'
	assert app.draft is None and app.document.text==source


def test_code_label_reference_copies_markup_reference(app: Application) -> None:
	"""Verify code label reference copies markup reference.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note'])
	set_document(app,'#note(target: <intro>)[Body]')
	app.open_component(app.document.index.components[0]);app.update()
	code=app.draft.arguments_text
	menu=popup(app,code,code.get('1.0','end-1c').index('<intro>')+1)
	menu.invoke('Copy as Reference');assert app.clipboard_get()=='@intro'
	app.draft.cancel()


def test_prose_and_raw_text_do_not_offer_reference_copy(app: Application) -> None:
	"""Verify prose and raw text do not offer reference copy.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='Text `@literal`'
	set_document(app,source)
	for offset in (1,source.index('@literal')+1):
		menu=popup(app,offset=offset)
		assert 'Copy as Reference' not in labels(menu)
		menu.unpost()
