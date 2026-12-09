from __future__ import annotations
from pathlib import Path

import pytest

from tyx.core.document import Document
from tyx.core.syntax import Index


def test_unedited_round_trip_exact_bytes(tmp_path: Path) -> None:
	"""Verify unedited round trip exact bytes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / "original.typ"
	data = b'\xef\xbb\xbf= Heading\r\n\r\nText $x$ // comment\r\n'
	path.write_bytes(data)
	doc = Document.load(path)
	doc.save()
	assert path.read_bytes() == data


def test_equation_edit_preserves_surrounding_bytes(tmp_path: Path) -> None:
	"""Verify equation edit preserves surrounding bytes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / "original.typ"
	data = b'// keep\r\n\r\n$ x $ <eq-x>\r\nTail  \r\n'
	path.write_bytes(data)
	doc = Document.load(path)
	span = doc.index.equations[0]
	doc.replace(span.start, span.end, "$ x^2 $")
	doc.save()
	assert path.read_bytes() == data.replace(b"$ x $", b"$ x^2 $")


def test_undo_redo_transaction() -> None:
	"""Verify undo redo transaction."""
	doc = Document("$x$ <a> and @a")
	doc.rename_label("a", "b")
	assert doc.text == "$x$ <b> and @b"
	doc.undo(0)
	assert doc.text == "$x$ <a> and @a"
	doc.redo(0)
	assert doc.text == "$x$ <b> and @b"


def test_rename_does_not_touch_comments_strings_math_or_raw() -> None:
	"""Verify rename does not touch comments strings math or raw."""
	doc = Document('$x$ <a>\n@a\n// @a <a>\n`@a <a>`\n#let s = "@a <a>"\n$ "@a" $')
	doc.rename_label("a", "b")
	assert doc.text == '$x$ <b>\n@b\n// @a <a>\n`@a <a>`\n#let s = "@a <a>"\n$ "@a" $'


def test_duplicate_rename_rejected() -> None:
	"""Verify duplicate rename rejected."""
	doc = Document("$x$ <a>\n$y$ <a>")
	with pytest.raises(ValueError):
		doc.rename_label("a", "b")


def test_index_nested_literals_and_unclosed_equation() -> None:
	"""Verify index nested literals and unclosed equation."""
	source = '// $hidden$\n/* $a$ /* $b$ */ */\n`$raw$`\n\\$escaped\n"Quote" $x$\n#figure([$nested$], caption: [@eq]) <fig>\n$unfinished'
	index = Index(source)
	assert [source[s.start:s.end] for s in index.equations] == ["$x$"]
	assert [s.name for s in index.labels] == ["fig"]
	assert [s.name for s in index.references] == ["eq"]


def test_context_multiline_and_layout_filter() -> None:
	"""Verify context multiline and layout filter."""
	source = '#set page(width: 100pt)\n#set text(size: 12pt)\n#let force(m, a) = {\n m * a\n}\n$ #force(2, 3) $'
	index = Index(source)
	context = index.context_before(index.equations[0].start)
	assert "#set page" not in context
	assert "#set text" in context
	assert "m * a" in context


def test_targets_and_issues() -> None:
	"""Verify targets and issues."""
	index = Index("= Heading <h>\n$x$ <eq>\n#figure(table(columns: 1, [x])) <t>\n@missing @eq")
	assert [(t.kind, t.label.name) for t in index.targets] == [("heading", "h"), ("equation", "eq"), ("table", "t")]
	assert index.problems == ([], ["missing"])


def test_nested_reference_rename() -> None:
	"""Verify nested reference rename."""
	doc = Document('$x$ <eq>\n#figure([See @eq], caption: [Result]) <fig>')
	doc.rename_label("eq", "motion")
	assert "See @motion" in doc.text


def test_save_failure_keeps_dirty_state(tmp_path: Path) -> None:
	"""Verify save failure keeps dirty state.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	doc = Document("old")
	doc.replace(0, 3, "new")
	with pytest.raises(OSError):
		doc.save(tmp_path / "missing" / "file.typ")
	assert doc.dirty


def test_external_changes_are_not_overwritten(tmp_path: Path) -> None:
	"""Verify external changes are not overwritten.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = tmp_path / "notes.typ"
	path.write_text("Original")
	doc = Document.load(path)
	doc.replace(0, 8, "My edit")
	path.write_text("External edit")
	with pytest.raises(OSError, match="changed on disk"):
		doc.save()
	assert path.read_text() == "External edit"
	assert doc.dirty


def test_explicit_equation_function_remains_source() -> None:
	"""Verify explicit equation function remains source."""
	source = '#math.equation(block: true, $x$)\n$y$'
	index = Index(source)
	assert [source[s.start:s.end] for s in index.equations] == ["$y$"]


def test_explicit_reference_rename_and_function_body() -> None:
	"""Verify explicit reference rename and function body."""
	doc = Document('$x$ <eq>\n#ref(<eq>)\n#link(<eq>)[see]\n#let see() = [See @eq]\n// #ref(<eq>)\n`#ref(<eq>)`')
	doc.rename_label("eq", "motion")
	assert doc.text == '$x$ <motion>\n#ref(<motion>)\n#link(<motion>)[see]\n#let see() = [See @motion]\n// #ref(<eq>)\n`#ref(<eq>)`'


def test_command_spans_code_math_and_excluded_literals() -> None:
	"""Verify command spans code math and excluded literals."""
	source = '#set text(size: 12pt)\n#emph[Hello #name]\n// #comment\n`#raw` \\#escaped\n$ #mass a $'
	commands = [source[s.start:s.end] for s in Index(source).commands]
	assert '#set text(size: 12pt)' in commands
	assert '#emph' in commands
	assert '#name' in commands
	assert '#mass' in commands
	assert not any(text in commands for text in ('#comment', '#raw', '#escaped'))


def test_reference_sentence_period_is_not_part_of_label() -> None:
	"""Verify reference sentence period is not part of label."""
	index = Index('See @figure-one. Also @eq.part.')
	assert [reference.name for reference in index.references] == ['figure-one', 'eq.part']
