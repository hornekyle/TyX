"""Report and active selection counts leave source and status messages intact."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.core.document import Document
	from tyx.ui.editor.text import WritingText
	import pytest


from types import SimpleNamespace
from tests.ui.test_gui import app, set_document, wait_for, pytestmark


def select(app: Application, editor: WritingText, first: Any, last: Any) -> None:
	"""Select the statistics GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	editor : WritingText
		Text editor that owns the source-to-display projection.
	first : object
		First value or interval in the operation.
	last : object
		Last value or interval in the operation.
	"""
	editor.tag_remove('sel', '1.0', 'end')
	editor.tag_add('sel', editor.widget_index(first), editor.widget_index(last))
	app.selection_status.schedule(SimpleNamespace(widget=editor))
	wait_for(app, lambda: app.selection_status.timer is None)


def test_report_menu_and_counts(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify report menu and counts.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.dialogs.statistics import StatisticsDialog
	set_document(app, 'Hello world $x$ <eq> @eq\n#figure(caption:[Caption])[Body] <fig>')
	document = app.document
	dialog = StatisticsDialog(app)
	assert dialog.counts['words'] == 4
	assert dialog.counts['equations'] == 1 and dialog.counts['figures'] == 1
	assert dialog.tree.item('labels', 'values') == ('2',)
	dialog.accept()
	assert app.document is document and not document.dirty
	labels = [app.view_menu.entrycget(i, 'label') for i in range(app.view_menu.index('end') + 1)]
	assert 'Document statistics…' in labels
	monkeypatch.setattr(StatisticsDialog, 'show', lambda self: self.destroy())
	app.show_statistics()


def test_report_recognizes_table_after_figure_body_setup(app: Application) -> None:
	"""Verify report recognizes table after figure body setup.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.dialogs.statistics import StatisticsDialog
	set_document(app, '#figure(caption:[Table caption])[\n'
		'// layout\n#set text(size:10pt)\n'
		'#align(center)[#table(columns:2,[A],[B])]\n] <tab>')
	dialog = StatisticsDialog(app)
	try:
		assert dialog.tree.item('tables', 'values') == ('1',)
		assert dialog.tree.item('figures', 'values') == ('0',)
	finally:
		dialog.destroy()


def test_selection_counts_folded_source_and_preserves_status(app: Application) -> None:
	"""Verify selection counts folded source and preserves status.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = 'Hello world $x$ #figure(caption:[Some caption])[Body words] <fig>'
	set_document(app, source)
	app.status.set('Existing status message')
	select(app, app.editor, 0, len(source))
	assert app.selection_status.text.get() == 'Selected: 6 words'
	assert app.status.get() == 'Existing status message'
	app.source_mode.set(True); app.toggle_source(); app.update()
	select(app, app.editor, 0, len(source))
	assert app.selection_status.text.get() == 'Selected: 6 words'
	select(app, app.editor, 0, 5)
	assert app.selection_status.text.get() == 'Selected: 1 word'
	app.editor.tag_remove('sel', '1.0', 'end')
	app.selection_status.schedule(SimpleNamespace(widget=app.editor))
	wait_for(app, lambda: app.selection_status.timer is None)
	assert app.selection_status.text.get() == ''


def test_selection_reuses_count_and_checks_only_selected_range(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify selection reuses count and checks only selected range.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.editor import selection_status
	set_document(app, 'First words\n' + 'Many other words.\n' * 100)
	calls = []
	original = selection_status.word_count
	def count(document: Document, start: int, end: int) -> Any:
		"""Return the count for the statistics GUI.

		Parameters
		----------
		document : Document
			Source document or shared document model.
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.

		Returns
		-------
		object
			The count for the statistics GUI.
		"""
		calls.append((start, end))
		return original(document, start, end)
	monkeypatch.setattr(selection_status, 'word_count', count)
	select(app, app.editor, 0, 5)
	assert calls == [(0, 5)]
	app.selection_status.update()
	assert calls == [(0, 5)]


def test_selection_in_nested_body_and_destroyed_editor(app: Application) -> None:
	"""Verify selection in nested body and destroyed editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, '#figure(caption:[Caption])[Body prose $x$]')
	app.open_component(app.document.index.figures[0].span)
	body = app.draft.body
	select(app, body.editor, 0, len(body.document.text))
	assert app.selection_status.text.get() == 'Selected: 2 words'
	app.draft.cancel(); app.update()
	app.selection_status.update()
	assert app.selection_status.text.get() == ''


def test_selection_clears_on_switching_document(app: Application) -> None:
	"""Verify selection clears on switching document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, 'One two three')
	select(app, app.editor, 0, 7)
	assert app.selection_status.count == 2
	app.new(); app.update()
	wait_for(app, lambda: app.selection_status.timer is None)
	assert app.selection_status.text.get() == ''
