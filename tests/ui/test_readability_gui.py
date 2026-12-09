"""Reading-level UI shows all scores/formulas without altering source."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,set_document,pytestmark
from tyx.ui.dialogs.readability import ReadingLevelDialog


def test_menu_scores_formulas_and_document_state(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify menu scores formulas and document state.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app,'The cat sat on the mat. The dog ran home.')
	document=app.document;before=document.text;dirty=document.dirty
	dialog=ReadingLevelDialog(app)
	assert dialog.counts.words==10 and dialog.counts.sentences==2
	assert len(dialog.tree.get_children())==4
	text=dialog.explanation.get('1.0','end-1c')
	for name in ('Flesch Reading Ease','Flesch–Kincaid','Automated Readability','Coleman–Liau'):assert name in text
	for constant in ('206.835','15.59','21.43','0.0588'):assert constant in text
	assert 'Short sample' in dialog.notes.cget('text')
	dialog.accept()
	assert document.text==before and document.dirty==dirty
	labels=[app.view_menu.entrycget(i,'label') for i in range(app.view_menu.index('end')+1)]
	assert 'Reading level…' in labels
	monkeypatch.setattr(ReadingLevelDialog,'show',lambda self:self.destroy())
	app.show_reading_level()


def test_empty_document_and_active_tab_scope(app: Application) -> None:
	"""Verify empty document and active tab scope.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'// Code only\n$ x $\n#let x = 1')
	dialog=ReadingLevelDialog(app)
	assert all(dialog.tree.item(key,'values')[0]=='N/A' for key in dialog.tree.get_children())
	dialog.destroy()
	app.new();set_document(app,'One clear sentence.')
	dialog=ReadingLevelDialog(app)
	assert dialog.counts.words==3 and dialog.counts.sentences==1
	dialog.destroy()


def test_pending_component_edit_is_explained(app: Application) -> None:
	"""Verify pending component edit is explained.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#figure(caption:[Caption])[Body words.]')
	app.open_component(app.document.index.figures[0].span)
	draft=app.draft
	dialog=ReadingLevelDialog(app)
	assert 'Apply pending component edits' in dialog.notes.cget('text')
	dialog.destroy()
	assert app.draft is draft
