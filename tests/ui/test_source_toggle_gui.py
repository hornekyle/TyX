"""Verify source toggles replace only the affected representation.

Source toggles replace a representation, without diffing unrelated token
streams.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,set_document,pytestmark


def test_toggle_skips_character_diff_parser_and_navigation_rebuild(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify toggle skips character diff parser and navigation rebuild.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.editor import text as editor
	from tyx.core import document
	app.spell_enabled.set(False)
	monkeypatch.setattr(app.renderer,'request',lambda requests:None)
	source='= Heading <head>\n'+''.join(f'Repeated prose $ x_{i} + y = z $ after.\n' for i in range(180))+'Unicode λ 🙂 end\n'
	set_document(app,source)
	index=app.document.index;revision=app.document.revision
	def unexpected(*args: Any,**kw: Any) -> None:
		"""Return the unexpected for the source toggle GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kw : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Unnecessary work during a source toggle')
	monkeypatch.setattr(document,'Index',unexpected)
	monkeypatch.setattr(app,'refresh_index',unexpected)
	monkeypatch.setattr(editor,'changed_opcodes',unexpected)
	for mode in (True,False,True,False):
		app.source_mode.set(mode);app.toggle_source();app.update()
		assert app.editor.projection_ready and app.document.text==source
		assert app.document.index is index and app.document.revision==revision
		assert len(app.editor.equation_widgets)==(0 if mode else 180)
		if mode:assert app.editor.get('1.0','end-1c')==source
		end=source.index('Unicode')
		assert app.editor.source_offset(app.editor.widget_index(end))==end


def test_toggle_does_not_project_other_split_view(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify toggle does not project other split view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.spell_enabled.set(False)
	monkeypatch.setattr(app.renderer,'request',lambda requests:None)
	set_document(app,'Before $x$ after\n= Heading <head>\nSee @head.')
	first=app.active_view;widget=first.editor.equation_widgets[0]
	app.workspace.split('horizontal');second=app.active_view
	def unexpected(*args: Any,**kw: Any) -> None:
		"""Return the unexpected for the source toggle GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kw : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Sibling view rebuilt')
	monkeypatch.setattr(first.editor,'project',unexpected)
	for mode in (True,False):
		second.source_mode.set(mode);second.toggle_source();app.update()
		assert not first.source_mode.get() and first.editor.equation_widgets[0] is widget
		assert widget.winfo_exists()


def test_source_edit_undo_and_nested_folded_components_still_work(app: Application) -> None:
	"""Verify source edit undo and nested folded components still work.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source='Unicode λ 🙂\n#figure(caption:[Caption $x$])[Body $y$] <fig>\nTail'
	set_document(app,source)
	app.source_mode.set(True);app.toggle_source()
	app.editor.insert('end-1c',' changed')
	app.undo();assert app.document.text==source
	app.redo();assert app.document.text==source+' changed'
	app.source_mode.set(False);app.toggle_source();app.update()
	assert len(app.editor.figure_widgets)==1
	app.open_component(app.document.index.figures[0].span)
	body=app.draft.body
	for mode in (True,False):
		body.source_mode.set(mode);body.toggle_source();app.update()
		assert body.editor.projection_ready
		assert len(body.editor.equation_widgets)==(0 if mode else 1)
	app.draft.apply()
	assert app.document.text==source+' changed'
