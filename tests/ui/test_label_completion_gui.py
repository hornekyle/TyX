"""Completion against live document/include indexes and source-safe contexts."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from pathlib import Path
import pytest
from tests.ui.test_gui import app, set_document, wait_for
from tyx.core.document import Document


def prepare(app: Application, source: str) -> Any:
	"""Prepare the label completion GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	source : str
		Source text or source resource consumed by the operation.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	set_document(app,source)
	app.deiconify();app.update()
	editor=app.editor
	editor.mark_set('insert','end-1c');editor.focus_force();app.update()
	return editor,editor.label_completion


def test_label_completion_filters_accepts_one_undo_and_keeps_popup(app: Application) -> None:
	"""Verify label completion filters accepts one undo and keeps popup.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	editor,c=prepare(app,'= One <alpha>\n= Two <alpine>\n= Three <beta>\nSee @a')
	c.update();assert [x[0] for x in c.matches]==['alpha','alpine']
	popup=c.popup
	editor.insert('insert','lp');c.update();assert c.popup is popup
	editor.insert('insert','h');c.update();assert c.matches==( ('alpha','alpha'), )
	editor.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert app.document.text.endswith('See @alpha') and c.popup is None
	app.undo();assert app.document.text.endswith('See @alph')


@pytest.mark.parametrize('ending',['email@al','\\@al','`@al`','// @al','$@al$','#let text = "@al"'])
def test_label_completion_excludes_nonprose(app: Application,ending: Any) -> None:
	"""Verify label completion excludes nonprose.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	ending : object
		Test case ending supplied to this regression check.
	"""
	editor,c=prepare(app,'= One <alpha>\n'+ending)
	# Put insertion inside opaque delimiters rather than just after them.
	if ending.endswith(('`','$','"')):editor.mark_set('insert','end-2c')
	assert c.current_command() is None
	c.update();assert c.popup is None


def test_label_literals_in_code_and_include_names(app: Application,tmp_path: Path) -> None:
	"""Verify label literals in code and include names.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	editor,c=prepare(app,'= One <alpha>\n#ref(<bet>)')
	included=Document('= Included <beta>\n$z$ <beta-equation>');included.path=tmp_path/'part.typ'
	app.project_documents.append(included)
	editor.mark_set('insert',editor.widget_index(app.document.text.index('>)')))
	c.update();assert [x[0] for x in c.matches]==['beta','beta-equation']
	assert 'part.typ' in c.descriptions['beta']
	c.accept();assert app.document.text.endswith('#ref(<beta>)')


def test_markup_new_label_does_not_offer_existing_labels(app: Application) -> None:
	"""Verify markup new label does not offer existing labels.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	editor,c=prepare(app,'= One <alpha>\n= New <al')
	assert c.current_command() is None


def test_nested_caption_completes_parent_labels(app: Application) -> None:
	"""Verify nested caption completes parent labels.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'= One <alpha>\n#figure(caption:[See @al])[body] <fig>')
	app.deiconify();app.update();app.open_component(app.document.index.figures[0].span);app.update()
	session=app.draft.caption
	editor=session.editor;editor.mark_set('insert','end-1c');editor.focus_force();app.update()
	c=editor.label_completion;c.update();assert c.matches==( ('alpha','alpha'), )
	c.accept();assert session.document.text=='See @alpha'
	assert 'caption:[See @al]' in app.document.text


@pytest.mark.parametrize('display',[False,True])
@pytest.mark.parametrize('source_mode',[False,True])
def test_insert_empty_equation_and_cursor_inside(app: Application,display: Any,source_mode: Any) -> None:
	"""Verify insert empty equation and cursor inside.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	display : object
		Test case display supplied to this regression check.
	source_mode : object
		Test case source mode supplied to this regression check.
	"""
	set_document(app,'')
	if source_mode:app.source_mode.set(True);app.toggle_source()
	app.insert_equation(display)
	assert app.document.text=='$$'
	if source_mode:
		assert app.editor.source_offset('insert')==1
	else:
		app.update();assert app.draft.value=='$$'
		assert app.draft.code.index('insert')=='1.1'
		assert app.draft.display_equation==display
		app.draft.code.insert('insert','x');app.draft.request_preview()
		wait_for(app,lambda: app.draft.key in app.renderer.cache)
		app.draft.apply()
		assert app.document.text=='$x$'


def test_label_completion_respects_remapped_accept_shortcut(app: Application) -> None:
	"""Verify label completion respects remapped accept shortcut.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	editor,c=prepare(app,'= One <alpha>\nSee @al')
	app.shortcuts.values['completion_accept']='<F8>'
	c.update()
	editor.event_generate('<KeyPress>',keysym='Tab');app.update()
	assert app.document.text.endswith('See @al\t') and c.popup is None
	editor.delete('insert-1c','insert');c.update()
	editor.event_generate('<KeyPress>',keysym='F8');app.update()
	assert app.document.text.endswith('See @alpha')


def test_label_completion_in_figure_code_arguments(app: Application) -> None:
	"""Verify label completion in figure code arguments.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'= One <alpha>\n#figure(caption:[], supplement: [@al])[body] <fig>')
	app.deiconify();app.update();app.open_component(app.document.index.figures[0].span);app.update()
	editor=app.draft.arguments_text;value=editor.get('1.0','end-1c')
	cursor=value.index('@al')+3
	editor.mark_set('insert',f'1.0+{cursor}c');editor.focus_force();app.update()
	c=editor.label_completion;c.update();assert c.matches==( ('alpha','alpha'), )
	editor.event_generate('<KeyPress>',keysym='Return');app.update()
	assert '@alpha]' in editor.get('1.0','end-1c')
	editor.edit_undo();assert editor.get('1.0','end-1c')==value
	assert '@al]' in app.document.text
