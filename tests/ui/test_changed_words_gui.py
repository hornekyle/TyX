"""Unchanged words on the same edited line retain their spelling and drawings."""
from __future__ import annotations
from typing import Any, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,set_document,wait_for,pytestmark


def setup_spelling(app: Application,monkeypatch: pytest.MonkeyPatch,source: str) -> Any:
	"""Return the setup spelling for the changed words GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	source : str
		Source text or source resource consumed by the operation.

	Returns
	-------
	object
		The setup spelling for the changed words GUI.
	"""
	app.deiconify();app.spell_language='en_US'
	batches=[]
	def check(language: str,words: Iterable[str],cancel: Any | None=None) -> Any:
		"""Check the condition required by the enclosing regression case.

		Parameters
		----------
		language : str
			Language or dictionary identifier for the requested operation.
		words : Iterable[str]
			Test case words supplied to this regression check.
		cancel : object | None, optional
			Test case cancel supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		batches.append(list(words))
		return {word:['fixed'] for word in words if word.startswith('typo')}
	monkeypatch.setattr(app.spell_service,'check',check)
	set_document(app,source)
	overlay=app.editor.spelling
	wait_for(app,lambda:overlay.pending_ranges==[] and overlay.future is None)
	return overlay,batches


def finish(app: Application,overlay: Any) -> None:
	"""Finish the changed words GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	overlay : object
		Test case overlay supplied to this regression check.
	"""
	wait_for(app,lambda:overlay.pending_ranges==[] and overlay.future is None)


def test_new_word_keeps_same_line_mistakes_and_never_rechecks_neighbors(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify new word keeps same line mistakes and never rechecks neighbors.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	overlay,batches=setup_spelling(app,monkeypatch,'typoFirst correct typoLast')
	wait_for(app,lambda:len(overlay.canvases)==2)
	records=dict(overlay.records);drawings=dict(overlay.drawings)
	app.editor.insert('1.10','new ');finish(app,overlay)
	assert batches[-1]==['new']
	assert overlay.records==records and overlay.drawings==drawings
	app.editor.insert('1.1','X');finish(app,overlay)
	assert batches[-1]==['tXypoFirst']
	assert [item[2] for item in overlay.mistakes]==['typoLast']
	assert next(record for record in overlay.records.values() if record.word=='typoLast') is next(record for record in records.values() if record.word=='typoLast')


def test_delete_whole_word_keeps_adjacent_squiggle_and_cleans_deleted_marks(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify delete whole word keeps adjacent squiggle and cleans deleted marks.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	overlay,batches=setup_spelling(app,monkeypatch,'typoGone typoStay')
	record=next(record for record in overlay.records.values() if record.word=='typoStay')
	app.editor.delete('1.0','1.9');finish(app,overlay)
	assert len(batches)==1
	assert list(overlay.records.values())==[record]
	assert overlay.mistakes[0][2]=='typoStay'


def test_splitting_joining_and_accumulated_keystrokes_check_only_changed_words(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify splitting joining.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	overlay,batches=setup_spelling(app,monkeypatch,'before joined after')
	app.editor.insert('1.9',' ');finish(app,overlay)
	assert batches[-1]==['jo','ined']
	app.editor.delete('1.9','1.10');finish(app,overlay)
	assert batches[-1]==['joined']
	app.editor.insert('1.9','X');app.editor.insert('1.10','Y');app.editor.insert('1.11','Z');finish(app,overlay)
	assert batches[-1]==['joXYZined']


def test_new_url_removes_old_squiggle_and_prefix_removal_checks_newly_eligible_words(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify new URL removes old squiggle.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	overlay,batches=setup_spelling(app,monkeypatch,'keep typoDomain.com after')
	assert len(overlay.mistakes)==1
	app.editor.insert('1.5','www.');finish(app,overlay)
	assert len(batches)==1 and not overlay.records
	app.editor.delete('1.5','1.9');finish(app,overlay)
	assert batches[-1]==['typoDomain','com']
	assert [item[2] for item in overlay.mistakes]==['typoDomain']


def test_whole_word_replacement_releases_old_marks(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify whole word replacement releases old marks.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	overlay,batches=setup_spelling(app,monkeypatch,'typoOld typoNeighbor')
	neighbor=next(record for record in overlay.records.values() if record.word=='typoNeighbor')
	app.editor.replace('1.0','1.7','typoNew');finish(app,overlay)
	assert batches[-1]==['typoNew']
	assert sorted(record.word for record in overlay.records.values())==['typoNeighbor','typoNew']
	assert neighbor in overlay.records.values()
	app.editor.replace('1.0','1.7','correct');finish(app,overlay)
	assert list(overlay.records.values())==[neighbor]
	assert len([name for name in app.editor.mark_names() if name.startswith('spell_')])==2


def test_random_edits_match_fresh_spelling_without_orphaned_records(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify random edits match fresh spelling without orphaned records.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import random
	from tyx.core.prose import prose_words
	app.deiconify();app.spell_language='en_US'
	monkeypatch.setattr(app.spell_service,'check',lambda language,words,cancel=None:{word:[] for word in words})
	set_document(app,'same word same word\nUnicode λambda second line')
	overlay=app.editor.spelling;overlay.DELAY_MS=1
	finish(app,overlay)
	rng=random.Random(209)
	for _ in range(75):
		source=app.document.text
		a=rng.randrange(len(source)+1);b=min(len(source),a+rng.randrange(4))
		value=rng.choice(('',' ', '\n','a','same','λ',','))
		if source[a:b]==value:continue
		app.editor.replace(app.editor.widget_index(a),app.editor.widget_index(b),value)
		finish(app,overlay)
		expected=list(prose_words(app.document.text,app.document.index))
		assert sorted(item[:3] for item in overlay.mistakes)==sorted(expected)
		assert len(overlay.records)==len(expected)
