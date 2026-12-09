from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tests.ui.test_gui import app, set_document, wait_for, pytestmark
from tyx.settings.preferences import Preferences


def test_math_preference_refreshes_existing_and_draft_previews(app: Application) -> None:
	"""Verify math preference refreshes existing and draft previews.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='Inline $x$ and display\n$ x^2 $\n'
	set_document(app,source)
	views=list(app.editor._views.values())
	before=[view.widget.render_request for view in views]
	dialog=app.show_preferences('Fonts')
	dialog.font_vars['math']['size'].set('20')
	assert dialog.apply(True)
	assert app.document.text==source
	assert list(app.editor._views.values())==views
	for old,view in zip(before,views):
		assert view.widget.render_request.math_size==20
		assert view.widget.render_request.key!=old.key
	assert Preferences(app.preferences.path).editor_fonts['math']['size']==20
	app.open_equation(app.document.index.equations[0])
	draft=app.draft
	draft.code.insert('end-2c',' + 1')
	draft.request_preview()
	value=draft.code.get('1.0','end-1c')
	dialog=app.show_preferences('Fonts')
	dialog.font_vars['math']['size'].set('18')
	assert dialog.apply(True)
	assert app.draft is draft and draft.code.get('1.0','end-1c')==value
	assert draft.preview_request.math_size==18
	assert app.document.text==source
