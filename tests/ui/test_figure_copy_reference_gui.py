"""Labeled figure menus copy their reference without unfolding or editing."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tests.ui.test_gui import app,set_document,pytestmark
from tests.ui.test_editor_menu_gui import popup,labels


def test_folded_figure_copy_reference_and_unlabeled_figure(app: Application) -> None:
	"""Verify folded figure copy reference and unlabeled figure.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='#figure(caption:[Caption])[Body] <fig-one>\nAfter'
	set_document(app,source)
	block=app.editor.figure_widgets[0]
	menu=popup(app,offset=0)
	assert 'Copy Reference' in labels(menu)
	menu.invoke('Copy Reference')
	assert app.clipboard_get()=='@fig-one' and app.editor.figure_widgets[0] is block
	assert app.draft is None and app.document.text==source and not app.document.dirty
	set_document(app,'#figure(caption:[])[Body]')
	menu=popup(app)
	assert 'Copy Reference' not in labels(menu)
	menu.unpost()


def test_figure_indicator_context_menu_routes_to_reference_copy(app: Application) -> None:
	"""Verify figure indicator context menu routes to reference copy.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[])[Body] <plot>')
	app.deiconify();app.update()
	block=app.editor.figure_widgets[0]
	block.indicator.event_generate('<Button-3>',x=2,y=2);app.update()
	menu=app.editor.editor_menu.menu
	assert 'Copy Reference' in labels(menu)
	menu.invoke('Copy Reference');assert app.clipboard_get()=='@plot'
	assert app.draft is None
