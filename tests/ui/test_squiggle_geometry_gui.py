"""Compare actual squiggle window coordinates with Tk's displayed glyph boxes."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.editor.text import WritingText


import pytest
from tests.ui.test_gui import app, set_document, wait_for, pytestmark


def assert_aligned(editor: WritingText) -> None:
	"""Return the assert aligned for the squiggle geometry GUI.

	Parameters
	----------
	editor : WritingText
		Text editor that owns the source-to-display projection.
	"""
	overlay = editor.spelling
	assert overlay.drawings
	for (identity, row), canvas in overlay.drawings.items():
		record = overlay.records[identity]
		rows = {}
		for offset in range(len(record.word)):
			box = editor.bbox(f'{record.first}+{offset}c')
			if box:
				x, y, width, height = box
				left, right = rows.get(y+height-2, (x, x+width))
				rows[y+height-2] = min(left,x), max(right,x+width)
		y, (left, right) = sorted(rows.items())[row]
		left = max(0,left)
		right = min(right,editor.winfo_width()-2)
		# These are realized child-window positions, not place() option values:
		# Text's internal padding must not be added a second time.
		assert canvas.winfo_rootx()-editor.winfo_rootx() == left
		assert canvas.winfo_rooty()-editor.winfo_rooty() == y
		assert canvas.winfo_width() == right-left


@pytest.mark.parametrize('zoom', [30,100,200,400])
def test_squiggles_align_with_text_and_headings_at_each_zoom(app: Application, monkeypatch: pytest.MonkeyPatch, zoom: Any) -> None:
	"""Verify squiggles align with text and headings at each zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	zoom : object
		Display magnification as a percentage of the base size.
	"""
	app.deiconify(); app.spell_language='en_US'
	monkeypatch.setattr(app.spell_service,'check',lambda language,words,cancel=None:{word:[] for word in words})
	app.editor.configure(padx=19,pady=13,borderwidth=3,highlightthickness=2)
	set_document(app,'mispellled\n\n= misspelld\n\n'+'longmisspelledword'*8+'\n')
	app.set_zoom(zoom)
	wait_for(app,lambda:bool(app.editor.spelling.drawings))
	app.update()
	assert_aligned(app.editor)


def test_nested_fields_and_scrolling_keep_squiggles_aligned(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify nested fields and scrolling keep squiggles aligned.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify(); app.spell_language='en_US'
	monkeypatch.setattr(app.spell_service,'check',lambda language,words,cancel=None:{word:[] for word in words})
	set_document(app,'#figure(caption: [mispellled])[\n'+('mispellled body\n'*45)+']')
	app.open_component(app.document.index.figures[0].span)
	caption, body = app.draft.caption.editor, app.draft.body.editor
	for editor in (caption,body):
		editor.configure(padx=11,pady=9,borderwidth=4,highlightthickness=2)
		wait_for(app,lambda:bool(editor.spelling.drawings) and editor.spelling.paint_timer is None)
		app.update(); assert_aligned(editor)
	body.yview_moveto(.6)
	wait_for(app,lambda:body.spelling.paint_timer is None)
	app.update(); assert_aligned(body)


def test_existing_squiggles_follow_zoom_changes(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify existing squiggles follow zoom changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify(); app.spell_language='en_US'
	monkeypatch.setattr(app.spell_service,'check',lambda language,words,cancel=None:{word:[] for word in words})
	set_document(app,'mispellled\n= misspelld\n')
	wait_for(app,lambda:bool(app.editor.spelling.drawings))
	for zoom in (200,100,400,30):
		app.set_zoom(zoom)
		wait_for(app,lambda:app.editor.spelling.paint_timer is None)
		app.update(); assert_aligned(app.editor)
