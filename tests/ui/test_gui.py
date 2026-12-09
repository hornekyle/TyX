"""Integration tests require a display, e.g. xvfb-run python -m pytest."""
from __future__ import annotations
from typing import Any, Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import os
import time
import gc

import pytest

from tyx.ui.app import Application
from tyx.core.document import Document


pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="No Tk display")


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
	"""Create an isolated application instance for a GUI test.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.

	Yields
	------
	object
		Fixture value made available to the test until cleanup.
	"""
	monkeypatch.setenv("TYX_CONFIG_DIR", str(tmp_path / "config"))
	root = Application()
	root.withdraw()
	yield root
	root.after_cancel(root.poll_id)
	root.renderer.close()
	root.destroy()
	del root
	gc.collect()


def wait_for(app: Application, predicate: Any, timeout: int=20) -> None:
	"""Process UI events until the test condition is satisfied.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	predicate : object
		Condition checked to decide whether processing can continue.
	timeout : int, optional
		Maximum wait duration for the operation.
	"""
	deadline = time.monotonic() + timeout
	while not predicate() and time.monotonic() < deadline:
		app.update()
		time.sleep(0.02)
	assert predicate()


def set_document(app: Application, source: str) -> None:
	"""Install test source in the application and refresh its projection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	source : str
		Source text or source resource consumed by the operation.
	"""
	app.document = Document(source)
	app.changed(0)
	app.update()


def test_projection_mapping_unicode_and_atomic_deletion(app: Application) -> None:
	"""Verify projection mapping unicode and atomic deletion.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = "α 😀 before $x^2$ after $ y $ end\n"
	set_document(app, source)
	assert len(app.editor.equation_widgets) == 2
	for offset in (0, source.index("$"), source.index(" after"), len(source)):
		assert app.editor.source_offset(app.editor.widget_index(offset)) == offset
	span = app.document.index.equations[0]
	index = app.editor.widget_index(span.start)
	app.editor.delete(index)
	assert app.document.text == source[:span.start] + source[span.end:]
	app.undo()
	assert app.document.text == source


def test_clipboard_uses_source_and_paste_replaces_selection(app: Application) -> None:
	"""Verify clipboard uses source and paste replaces selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = "A $x$ B"
	set_document(app, source)
	app.editor.select_all()
	app.editor.copy()
	assert app.clipboard_get() == source
	app.editor.clipboard_clear()
	app.editor.clipboard_append("Replacement $y$")
	app.editor.paste()
	assert app.document.text == "Replacement $y$"
	app.undo()
	assert app.document.text == source


def test_source_mode_preserves_entire_document(app: Application) -> None:
	"""Verify source mode preserves entire document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = "// $comment$\n#let f(x) = x\nA $x$ B"
	set_document(app, source)
	app.source_mode.set(True)
	app.toggle_source()
	assert app.editor.get("1.0", "end-1c") == source
	app.editor.insert("end-1c", "!")
	assert app.document.text == source + "!"
	app.source_mode.set(False)
	app.toggle_source()
	assert app.document.text == source + "!"


def test_inline_apply_cancel_and_error(app: Application) -> None:
	"""Verify inline apply cancel and error.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, "Before $x$ <eq> after")
	span = app.document.index.equations[0]
	app.open_equation(span)
	app.draft.code.delete("1.0", "end")
	app.draft.code.insert("1.0", "$x^2$")
	app.draft.request_preview()
	wait_for(app, lambda: app.draft.key in app.renderer.cache)
	app.draft.apply()
	assert app.draft is None
	assert app.document.text == "Before $x^2$ <eq> after"
	app.undo()
	assert app.document.text == "Before $x$ <eq> after"
	app.open_equation(app.document.index.equations[0])
	app.draft.code.delete("1.0", "end")
	app.draft.code.insert("1.0", "$undefined_symbol$")
	app.draft.request_preview()
	wait_for(app, lambda: app.draft.key in app.renderer.cache)
	app.draft.apply()
	assert app.draft is not None
	app.cancel_equation()
	assert app.document.text == "Before $x$ <eq> after"


def test_render_cards_and_save_source(app: Application, tmp_path: Path) -> None:
	"""Verify render cards and save source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source = "Text $x$ and $ y^2 $\n"
	set_document(app, source)
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	assert all(app.renderer.cache[card.key].png for card in app.preview_bindings)
	path = tmp_path / "saved.typ"
	app.save_to(path)
	assert path.read_text() == source


def test_real_keyboard_typing_backspace_and_selection(app: Application) -> None:
	"""Verify real keyboard typing backspace and selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, "A $x$ B")
	app.editor.focus_force()
	app.editor.mark_set("insert", app.editor.widget_index(5))
	app.editor.event_generate("<BackSpace>")
	app.update()
	assert app.document.text == "A  B"
	app.undo()
	assert app.document.text == "A $x$ B"
	app.editor.mark_set("insert", "end-1c")
	app.editor.event_generate("<KeyPress>", keysym="exclam")
	app.update()
	assert app.document.text == "A $x$ B!"
	app.editor.tag_add("sel", "1.0", "end-1c")
	app.editor.event_generate("<KeyPress>", keysym="z")
	app.update()
	assert app.document.text == "z"


def test_rename_labeled_target_ui_command(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify rename labeled target UI command.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app, "$ x $ <eq-x> and @eq-x")
	app.tree.selection_set("file0/target0")
	monkeypatch.setattr('tyx.ui.dialogs.prompts.simpledialog.askstring', lambda *a, **k: "eq-motion")
	app.label_selected()
	assert app.document.text == "$ x $ <eq-motion> and @eq-motion"
	app.undo()
	assert app.document.text == "$ x $ <eq-x> and @eq-x"


def test_arrow_keys_and_forward_delete_around_equation(app: Application) -> None:
	"""Verify arrow keys and forward delete around equation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, "A $x$ B")
	app.editor.focus_force()
	app.editor.mark_set("insert", app.editor.widget_index(2))
	app.editor.event_generate("<Right>")
	assert app.editor.source_offset("insert") == 5
	app.editor.event_generate("<Shift-Left>")
	assert app.editor.selection() == (2, 5)
	app.editor.tag_remove("sel", "1.0", "end")
	app.editor.mark_set("insert", app.editor.widget_index(2))
	app.editor.event_generate("<Delete>")
	assert app.document.text == "A  B"


def test_reference_picker_inserts_existing_label(app: Application) -> None:
	"""Verify reference picker inserts existing label.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tkinter import ttk, Toplevel
	set_document(app, "$x$ <eq-x>\nText ")
	app.editor.mark_set("insert", "end-1c")
	app.pick_reference()
	dialog = next(w for w in app.winfo_children() if isinstance(w, Toplevel))
	button = next(w for w in dialog.winfo_children() if isinstance(w, ttk.Button))
	button.invoke()
	assert app.document.text == "$x$ <eq-x>\nText @eq-x"


def test_prose_edits_retain_widgets_images_and_requests(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify prose edits retain widgets images and requests.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app, "#let mass = 2\nBefore $x$ between $ y $ after\n")
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	widgets = list(app.editor.equation_widgets)
	cards = list(app.preview_bindings)
	images = [str(card.widget.cget("image")) for card in cards]
	def unexpected(*args: Any, **kwargs: Any) -> None:
		"""Return the unexpected for the GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError("An unchanged equation was recreated")
	monkeypatch.setattr(app, "make_equation", unexpected)
	# Edit context too: previews must remain untouched until explicitly refreshed.
	app.editor.insert("1.0", "// note\n")
	position = app.document.text.index("between")
	app.editor.insert(app.editor.widget_index(position), "new ")
	app.editor.insert("end-1c", "tail")
	app.editor.delete("end-2c", "end-1c")
	app.update()
	assert app.editor.equation_widgets == widgets
	assert all(new is old for new, old in zip(app.preview_bindings, cards))
	assert [str(card.widget.cget("image")) for card in app.preview_bindings] == images
	assert app.requests == []
	assert not app.renderer.pending
	assert all(widget.winfo_exists() for widget in widgets)
	app.undo()
	assert app.editor.equation_widgets == widgets


def test_edit_one_equation_preserves_the_other_and_click_offsets(app: Application) -> None:
	"""Verify edit one equation preserves the other and click offsets.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, "Before $x$ between $y$ after")
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	second = app.editor.equation_widgets[1]
	second_image = str(app.preview_bindings[1].widget.cget("image"))
	first = app.document.index.equations[0]
	app.open_equation(first)
	assert app.editor.equation_widgets[1] is second
	app.draft.code.delete("1.0", "end")
	app.draft.code.insert("1.0", "$x^2$")
	app.draft.request_preview()
	wait_for(app, lambda: app.draft.key in app.renderer.cache)
	app.draft.apply()
	assert app.editor.equation_widgets[1] is second
	assert str(app.preview_bindings[1].widget.cget("image")) == second_image
	app.editor.insert("1.0", "Prefix ")
	assert second.source_span == app.document.index.equations[1]
	app.update()
	second.preview_binding.widget.event_generate("<Button-1>")
	assert app.draft.span == app.document.index.equations[1]
	app.cancel_equation()


def test_reference_children_navigation_expansion_and_rename(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify reference children navigation expansion and rename.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	source = "$x$ <eq>\nFirst @eq\nSecond #ref(<eq>)\n#figure([Again @eq]) <fig>\nText <note>\nSee @note"
	set_document(app, source)
	children = app.tree.get_children("file0/target0")
	assert len(children) == 3
	assert all(app.tree.item(child, "values") == ("reference",) for child in children)
	app.tree.selection_set(children[1])
	app.goto_selected()
	span = app.reference_rows[children[1]]
	assert app.editor.source_offset("insert") == span.start
	assert app.editor.selection() == (span.start, span.end)
	app.tree.item("file0/target0", open=False)
	app.editor.insert("1.0", "\n")
	assert not app.tree.item("file0/target0", "open")
	assert app.tree.item(app.tree.get_children("file0/target0")[0], "text").startswith("Untitled:3:")
	# Renaming from a reference child acts on its owning label.
	app.tree.selection_set(app.tree.get_children("file0/target0")[1])
	monkeypatch.setattr('tyx.ui.dialogs.prompts.simpledialog.askstring', lambda *a, **k: "motion")
	app.label_selected()
	assert "@motion" in app.document.text
	assert "#ref(<motion>)" in app.document.text
	assert len(app.tree.get_children("file0/target0")) == 3
	assert not any(target.label.name == "note" for target in app.rows.values())


def test_toolbar_modes_and_persistence(app: Application) -> None:
	"""Verify toolbar modes and persistence.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.settings.preferences import Preferences
	for mode in ("icons", "text", "both"):
		app.toolbar_display.set(mode)
		app.configure_toolbar()
		for label, button in app.toolbar_buttons.items():
			assert bool(button.cget("image")) == (mode != "text")
			assert str(button.cget("text")) == ("" if mode == "icons" else label)
		assert Preferences().toolbar_display == mode
	assert not app.document.dirty


def test_explicit_refresh_updates_imported_equation(app: Application, tmp_path: Path) -> None:
	"""Verify explicit refresh updates imported equation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	values = tmp_path / "values.typ"
	values.write_text("#let mass = 2")
	app.document = Document('#import "values.typ": mass\n$#mass$', tmp_path / "notes.typ")
	app.changed(0)
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	before = app.editor.equation_widgets[0]
	key = app.preview_bindings[0].key
	width = app.photo(app.rendered_results[key]).width()
	values.write_text("#let mass = 123456789")
	app.editor.insert("end-1c", " text")
	assert app.editor.equation_widgets[0] is before
	assert app.photo(app.rendered_results[key]).width() == width
	app.refresh_images()
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	assert app.photo(app.rendered_results[key]).width() > width


def gutter_numbers(app: Application) -> Any:
	"""Return the gutter numbers for the GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.

	Returns
	-------
	object
		The gutter numbers for the GUI.
	"""
	app.update()
	app.gutter.redraw()
	return [int(app.gutter.itemcget(item, "text")) for item in app.gutter.find_withtag("line_number")]


def test_source_line_numbers_wrapping_and_collapsed_equation(app: Application) -> None:
	"""Verify source line numbers wrapping and collapsed equation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source = 'Before\n$ x\n+ y $\nAfter\n'
	set_document(app, source)
	assert gutter_numbers(app) == [1, 2, 4, 5]
	app.open_equation(app.document.index.equations[0])
	assert gutter_numbers(app) == [1, 2, 4, 5]
	app.cancel_equation()
	app.source_mode.set(True)
	app.toggle_source()
	assert gutter_numbers(app) == [1, 2, 3, 4, 5]
	set_document(app, 'word ' * 100 + '\nNext')
	assert gutter_numbers(app) == [1, 2]
	assert app.document.text == 'word ' * 100 + '\nNext'


def test_gutter_updates_after_scroll_and_newline_edit(app: Application) -> None:
	"""Verify gutter updates after scroll and newline edit.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, '\n'.join(f'Line {n}' for n in range(150)))
	assert gutter_numbers(app)[0] == 1
	app.editor.yview_moveto(0.5)
	assert gutter_numbers(app)[0] > 1
	app.editor.yview_moveto(0)
	app.editor.insert('1.0', '\n')
	assert gutter_numbers(app)[:3] == [1, 2, 3]
	app.undo()
	assert app.document.text.startswith('Line 0\nLine 1')


def test_commands_bold_red_and_source_is_unchanged(app: Application, tmp_path: Path) -> None:
	"""Verify commands bold red and source is unchanged.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tkinter import font
	source = '#set text(size: 11pt)\nHello #emph[world]\n// #comment\n`#raw` \\#escaped\n$x$'
	app.deiconify()
	set_document(app, source)
	assert app.editor.tag_cget('typst_command', 'foreground') == '#d62728'
	assert font.nametofont(app.editor.tag_cget('typst_command', 'font'), root=app).cget('weight') == 'bold'
	for command in ('#set', '#emph'):
		assert 'typst_command' in app.editor.tag_names(app.editor.widget_index(source.index(command)))
	for excluded in ('#comment', '#raw', '#escaped'):
		assert 'typst_command' not in app.editor.tag_names(app.editor.widget_index(source.index(excluded)))
	app.document.save(tmp_path / 'unchanged.typ')
	assert (tmp_path / 'unchanged.typ').read_text() == source
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	widget = app.editor.equation_widgets[0]
	app.editor.insert('1.0', '#let n = 2\n')
	assert app.editor.equation_widgets[0] is widget
	assert 'typst_command' in app.editor.tag_names('1.0')


def test_inline_command_highlighting_and_window_icon(app: Application) -> None:
	"""Verify inline command highlighting and window icon.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, '#let mass = 2\n$ #mass a $')
	app.open_equation(app.document.index.equations[0])
	assert 'typst_command' in app.draft.code.tag_names('1.2')
	assert len(app.application_icons) == 3
	assert [image.width() for image in app.application_icons] == [16, 32, 128]
	app.cancel_equation()


def test_figure_fields_fold_equations_and_apply_cancel(app: Application) -> None:
	"""Verify figure fields fold equations and apply cancel.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#let mass = 2\nBefore\n#figure(caption: [Value $ #mass $])[#not_a_real_command()] <fig>\nSee @fig\n$x$'
	app.deiconify()
	set_document(app, source)
	assert len(app.editor.figure_widgets) == 1
	main_equation = app.editor.equation_widgets[0]
	app.open_component(app.document.index.figures[0].span)
	figure = app.draft
	assert len(figure.caption.editor.equation_widgets) == 1
	assert figure.body.document.text == '#not_a_real_command()'
	assert 'typst_command' in figure.body.editor.tag_names('1.0')
	wait_for(app, lambda: all(card.populated for session in app.sessions() for card in session.preview_bindings))
	assert all('not_a_real_command' not in request.equation for session in app.sessions() for request in session.requests)
	figure.caption.editor.insert('1.0', 'New ')
	figure.label.set('result')
	figure.apply()
	assert app.draft is None
	assert 'caption: [New Value' in app.document.text
	assert 'See @result' in app.document.text
	assert app.editor.equation_widgets[0] is main_equation
	app.undo()
	assert app.document.text == source
	app.open_component(app.document.index.figures[0].span)
	app.draft.body.editor.insert('1.0', 'discard ')
	app.draft.cancel()
	assert app.document.text == source


def test_recursive_nested_figure_edits_and_reference_renames(app: Application) -> None:
	"""Verify recursive nested figure edits and reference renames.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#figure(caption: [Outer @inner])[#figure(caption: [Inner $x$])[#image("missing.png")] <inner>] <outer>\nSee @inner'
	app.deiconify()
	set_document(app, source)
	app.open_component(app.document.index.figures[0].span)
	outer = app.draft
	assert len(outer.body.editor.figure_widgets) == 1
	outer.body.open_component(outer.body.document.index.figures[0].span)
	inner = outer.body.draft
	assert len(inner.caption.editor.equation_widgets) == 1
	inner.label.set('renamed')
	inner.caption.editor.insert('1.0', 'Changed ')
	# Applying the outer figure also applies the still-open nested figure.
	outer.apply()
	assert app.draft is None
	assert 'caption: [Changed Inner $x$]' in app.document.text
	assert '<renamed>' in app.document.text
	assert app.document.text.count('@renamed') == 2
	assert len(app.document.undo_stack) == 1
	app.undo()
	assert app.document.text == source


def test_recursive_equation_edit_in_caption_uses_parent_context(app: Application) -> None:
	"""Verify recursive equation edit in caption uses parent context.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, '#let mass = 2\n#figure(caption: [Value $ #mass $])[body] <fig>')
	app.open_component(app.document.index.figures[0].span)
	caption = app.draft.caption
	caption.open_equation(caption.document.index.equations[0])
	caption.draft.code.delete('1.0', 'end')
	caption.draft.code.insert('1.0', '$ #mass^2 $')
	caption.draft.request_preview()
	wait_for(app, lambda: caption.draft.key in app.renderer.cache)
	assert not app.renderer.cache[caption.draft.key].error
	app.draft.apply()
	assert '$ #mass^2 $' in app.document.text
	assert app.draft is None


def test_recursive_cancel_discards_whole_subtree(app: Application) -> None:
	"""Verify recursive cancel discards whole subtree.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#figure(caption: [A])[#figure(caption: [B])[body] <b>] <a>'
	set_document(app, source)
	app.open_component(app.document.index.figures[0].span)
	body = app.draft.body
	body.open_component(body.document.index.figures[0].span)
	body.draft.label.set('renamed')
	body.draft.apply()
	assert '<renamed>' in body.document.text
	app.draft.cancel()
	assert app.document.text == source
	assert app.document.undo_stack == []


def test_nested_reference_navigation_unfolds_fields(app: Application) -> None:
	"""Verify nested reference navigation unfolds fields.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#figure(caption: [Outer])[#figure(caption: [See @outer])[body] <inner>] <outer>'
	app.deiconify()
	set_document(app, source)
	row = next(row for row, target in app.rows.items() if target.label.name == 'outer')
	child = app.tree.get_children(row)[0]
	app.tree.selection_set(child)
	app.goto_selected()
	assert app.draft is not None
	assert app.draft.body.draft is not None
	caption = app.draft.body.draft.caption
	assert caption.editor.selection() == (4, 10)
	assert app.active_session() is caption
	app.draft.cancel()


def test_nested_editor_undo_and_source_toggle_preserve_staged_source(app: Application) -> None:
	"""Verify nested editor undo and source toggle preserve staged source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#figure(caption: [Caption])[Before $x$ after] <fig>'
	app.deiconify()
	set_document(app, source)
	app.open_component(app.document.index.figures[0].span)
	body = app.draft.body
	body.editor.focus_force()
	body.editor.insert('1.0', 'New ')
	app.undo()
	assert body.document.text == 'Before $x$ after'
	app.redo()
	assert body.document.text == 'New Before $x$ after'
	body.source_mode.set(True)
	body.toggle_source()
	assert body.editor.get('1.0', 'end-1c') == 'New Before $x$ after'
	body.source_mode.set(False)
	body.toggle_source()
	assert len(body.editor.equation_widgets) == 1
	app.draft.apply()
	assert 'New Before $x$ after' in app.document.text


def test_caption_can_contain_nested_figure_and_body_errors_do_not_block_editing(app: Application) -> None:
	"""Verify caption can contain nested figure.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#figure(caption: [Outer #figure(caption: [Child])[#unsupported_body()] <child>])[#unsupported_outer()] <outer>'
	set_document(app, source)
	assert app.requests and app.requests[0].kind == 'figure'
	app.open_component(app.document.index.figures[0].span)
	assert len(app.draft.caption.editor.figure_widgets) == 1
	app.draft.caption.open_component(app.draft.caption.document.index.figures[0].span)
	assert app.draft.caption.draft.body.document.text == '#unsupported_body()'
	assert all(not session.requests for session in app.sessions())
	app.draft.apply()
	assert app.document.text == source
	assert not app.document.dirty


def test_nested_toolbar_preferences_and_equation_retention(app: Application) -> None:
	"""Verify nested toolbar preferences and equation retention.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, '#figure(caption: [Caption $x$])[body] <fig>')
	app.open_component(app.document.index.figures[0].span)
	caption = app.draft.caption
	wait_for(app, lambda: all(card.populated for card in caption.preview_bindings))
	widget = caption.editor.equation_widgets[0]
	image = str(caption.preview_bindings[0].widget.cget('image'))
	caption.editor.insert('1.0', 'New ')
	assert caption.editor.equation_widgets[0] is widget
	assert str(caption.preview_bindings[0].widget.cget('image')) == image
	app.toolbar_display.set('icons')
	app.configure_toolbar()
	for session in app.sessions():
		for button in getattr(session,"toolbar_buttons",{}).values():
			assert not button.cget('text')
			assert button.cget('image')
	app.draft.cancel()


def test_folded_figure_clipboard_and_byte_preserving_save(app: Application, tmp_path: Path) -> None:
	"""Verify folded figure clipboard and byte preserving save.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	data = b'// keep\r\n#figure(\r\n  caption: [Caption],\r\n)[\r\n  #image("missing.png")\r\n] <fig>\r\n'
	path = tmp_path / 'figure.typ'
	path.write_bytes(data)
	app.load_path(path)
	app.editor.select_all()
	app.editor.copy()
	assert app.clipboard_get() == data.decode().replace('\r\n', '\n')
	app.document.save()
	assert path.read_bytes() == data
	app.open_component(app.document.index.figures[0].span)
	app.draft.caption.editor.insert('end-1c', ' changed')
	app.draft.apply()
	app.document.save()
	assert path.read_bytes() == data.replace(b'Caption', b'Caption changed')


def test_opening_nested_editor_reveals_its_caret(app: Application) -> None:
	"""Verify opening nested editor reveals its caret.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, '\n' * 8 + '#figure(caption: [Outer])[#figure(caption: [Inner])[#rect()] <inner>] <outer>')
	app.open_component(app.document.index.figures[0].span)
	body = app.draft.body
	body.open_component(body.document.index.figures[0].span)
	editor = body.draft.body.editor
	def caret_visible() -> Any:
		"""Return the caret visible for the GUI.

		Returns
		-------
		object
			The caret visible for the GUI.
		"""
		box = editor.bbox('insert')
		if box is None:
			return False
		y = editor.winfo_rooty() + box[1]
		bottom = editor.winfo_rooty() + editor.winfo_height()
		return app.editor.winfo_rooty() <= y and bottom <= app.editor.winfo_rooty() + app.editor.winfo_height()
	wait_for(app, caret_visible)
	app.draft.cancel()


def test_full_figure_caption_wraps_and_reflows_without_recreating_widgets(app: Application) -> None:
	"""Verify full figure caption wraps and reflows without recreating widgets.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	caption = 'This caption must remain visible in full, including its final words. ' * 12 + 'FINAL WORDS'
	source = f'#figure(caption: [{caption}])[#rect()] <fig>\n$x$'
	set_document(app, source)
	placeholder = app.editor.figure_widgets[0]
	equation = app.editor.equation_widgets[0]
	assert placeholder.upper.document.text == caption
	wait_for(app, lambda: placeholder.upper.editor.winfo_reqheight() > 20)
	wide_height = placeholder.upper.editor.winfo_reqheight()
	assert wide_height > 20
	app.geometry('780x760')
	wait_for(app, lambda: placeholder.upper.editor.winfo_reqheight() > wide_height)
	assert app.editor.figure_widgets[0] is placeholder
	assert app.editor.equation_widgets[0] is equation
	assert app.document.text == source
	assert not app.document.dirty
	placeholder.edit()
	assert app.draft.caption.document.text == caption
	app.draft.cancel()


def test_figure_editor_fills_available_width_and_tracks_resize(app: Application) -> None:
	"""Verify figure editor fills available width and tracks resize.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.components.layout import editor_content_width
	app.deiconify()
	set_document(app, '#figure(caption: [Caption])[#figure(caption: [Inner])[body] <inner>] <outer>')
	app.open_component(app.document.index.figures[0].span)
	outer = app.draft
	wait_for(app, lambda: abs(outer.winfo_width() - (editor_content_width(app.editor) - 4)) <= 2)
	wide = outer.winfo_width()
	app.geometry('820x760')
	wait_for(app, lambda: outer.winfo_width() < wide)
	assert abs(outer.winfo_width() - (editor_content_width(app.editor) - 4)) <= 2
	outer.body.open_component(outer.body.document.index.figures[0].span)
	inner = outer.body.draft
	wait_for(app, lambda: abs(inner.winfo_width() - (editor_content_width(outer.body.editor) - 4)) <= 2)
	assert not app.document.dirty
	outer.cancel()


def test_figure_indentation_is_hidden_and_restored_recursively(app: Application) -> None:
	"""Verify figure indentation is hidden and restored recursively.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '#figure(caption:[\n\tCaption.\n])[\n\t#rect()\n\t#figure(caption:[Inner])[\n\t\t#circle()\n\t] <inner>\n] <outer>'
	set_document(app, source)
	app.open_component(app.document.index.figures[0].span)
	outer = app.draft
	assert outer.caption.document.text == 'Caption.'
	assert outer.body.document.text.startswith('#rect()\n#figure')
	outer.body.open_component(outer.body.document.index.figures[0].span)
	inner = outer.body.draft
	assert inner.body.document.text == '#circle()'
	inner.body.editor.insert('end-1c', ' changed')
	outer.apply()
	assert app.document.text == source.replace('#circle()', '#circle() changed')
	app.undo()
	assert app.document.text == source
	app.open_component(app.document.index.figures[0].span)
	app.draft.apply()
	assert app.document.text == source


def test_wheel_over_equation_image_and_figure_placeholder_scrolls_document(app: Application) -> None:
	"""Verify wheel over equation image and figure placeholder scrolls document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, '$x$\n#figure(caption: [Caption])[body] <fig>\n' + '\n'.join('line' for _ in range(150)))
	wait_for(app, lambda: all(card.populated for card in app.preview_bindings))
	app.editor.yview_moveto(0)
	app.update()
	before = app.editor.yview()[0]
	app.preview_bindings[0].widget.event_generate('<Button-5>')
	app.update()
	assert app.editor.yview()[0] > before
	app.editor.yview_moveto(0)
	app.update()
	app.editor.figure_widgets[0].upper.editor.event_generate('<MouseWheel>', delta=-120)
	app.update()
	assert app.editor.yview()[0] > 0


def test_autosized_body_wheel_bubbles_to_document(app: Application) -> None:
	"""Verify autosized body wheel bubbles to document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	body_source = '\n'.join(f'body {i}' for i in range(80))
	set_document(app, f'#figure(caption: [Caption])[{body_source}] <fig>\n' + '\n'.join('after' for _ in range(100)))
	app.open_component(app.document.index.figures[0].span)
	body = app.draft.body
	wait_for(app, lambda: body.auto_height.timer is None and body.editor.yview() == (0.0, 1.0))
	app.editor.yview_moveto(0)
	app.update()
	parent_before = app.editor.yview()[0]
	body.editor.event_generate('<Button-5>')
	app.update()
	assert body.editor.yview() == (0.0, 1.0)
	assert app.editor.yview()[0] > parent_before
	parent_before = app.editor.yview()[0]
	body.editor.event_generate('<Button-4>')
	app.update()
	assert body.editor.yview() == (0.0, 1.0)
	assert app.editor.yview()[0] < parent_before
	app.draft.cancel()


def test_gutter_realigns_when_inline_figure_grows(app: Application) -> None:
	"""Verify gutter realigns when inline figure grows.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source = '#figure(caption: [Caption])[body] <fig>\nAfter'
	set_document(app, source)
	app.open_component(app.document.index.figures[0].span)
	def aligned() -> Any:
		# Edge bars can put this line below the viewport as the editor grows.
		"""Return the aligned for the GUI.

		Returns
		-------
		object
			The aligned for the GUI.
		"""
		app.editor.see(app.editor.widget_index(source.index('After')))
		info = app.editor.dlineinfo(app.editor.widget_index(source.index('After')))
		if info is None:
			return False
		expected = info[1] + info[4] - app.gutter.number_font.metrics('ascent')
		for item in app.gutter.find_withtag('line_number'):
			if app.gutter.itemcget(item, 'text') == '2':
				return abs(app.gutter.coords(item)[1] - expected) <= 1
		return False
	wait_for(app, aligned)
	app.draft.cancel()


def test_display_equation_full_width_and_inline_equation_unchanged(app: Application) -> None:
	"""Verify display equation full width and inline equation unchanged.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.components.layout import editor_content_width
	app.deiconify()
	source = 'Inline $x$\n\n$ x^2 + y^2 $'
	set_document(app, source)
	app.open_equation(app.document.index.equations[0])
	inline = app.draft
	app.update()
	compact_width = inline.winfo_width()
	assert not inline.display_equation
	assert compact_width < editor_content_width(app.editor)
	app.geometry('1300x760')
	app.update()
	assert compact_width <= inline.winfo_width() < editor_content_width(app.editor)
	app.cancel_equation()
	app.open_equation(app.document.index.equations[1])
	display = app.draft
	wait_for(app, lambda: abs(display.winfo_width() - (editor_content_width(app.editor) - 4)) <= 2)
	assert display.display_equation
	wide = display.winfo_width()
	app.geometry('900x760')
	wait_for(app, lambda: display.winfo_width() < wide)
	assert abs(display.winfo_width() - (editor_content_width(app.editor) - 4)) <= 2
	assert app.document.text == source
	app.cancel_equation()


def test_nested_display_equation_width_and_live_mode_change(app: Application) -> None:
	"""Verify nested display equation width and live mode change.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.components.layout import editor_content_width
	app.deiconify()
	set_document(app, '#figure(caption: [Caption])[\n\t$\n\tx^2\n\t$\n] <fig>')
	app.open_component(app.document.index.figures[0].span)
	body = app.draft.body
	body.open_equation(body.document.index.equations[0])
	draft = body.draft
	wait_for(app, lambda: abs(draft.winfo_width() - (editor_content_width(body.editor) - 4)) <= 2)
	assert draft.display_equation
	draft.code.delete('1.0', 'end')
	draft.code.insert('1.0', '$x$')
	app.update()
	wait_for(app,lambda:not draft.display_equation)
	draft.code.delete('1.0', 'end')
	draft.code.insert('1.0', '$ x $')
	wait_for(app, lambda: draft.display_equation and abs(draft.winfo_width() - (editor_content_width(body.editor) - 4)) <= 2)
	app.draft.cancel()


def test_dock_panels_separate_labeled_references_and_heading_outline(app: Application) -> None:
	"""Verify dock panels separate labeled references and heading outline.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	source = '= First <first>\n== Unlabeled child\n$x$\n$ y $ <eq>\n#figure(caption: [C])[body] <fig>\n= Last\nSee @eq\nText <note>'
	app.deiconify()
	set_document(app, source)
	assert [target.label.name for target in app.rows.values()] == ['first', 'eq', 'fig']
	widgets = list(app.editor.equation_widgets)
	outline = app.dock_host.panels['outline']
	assert [outline.tree.item(row,'text') for row in outline.targets]==['First','Unlabeled child','Last']
	assert outline.tree.parent('file0/heading1')=='file0/heading0'
	assert outline.tree.parent('file0/heading2')=='file0'
	outline.tree.selection_set('file0/heading1');outline.go()
	assert app.editor.source_offset('insert')==source.index('== Unlabeled child')
	assert app.editor.equation_widgets==widgets
	assert app.document.text==source and not app.document.dirty


def test_dock_trees_keep_independent_expansion_and_selection(app: Application) -> None:
	"""Verify dock trees keep independent expansion and selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, '= First <first>\n== Child\n$x$ <eq>\nSee @eq')
	refs,outline = (app.dock_host.panels[name] for name in ('references','outline'))
	refs.tree.item('file0/target1',open=False);refs.tree.selection_set('file0/target1')
	outline.tree.item('file0/heading0',open=False);outline.tree.selection_set('file0/heading0')
	app.editor.insert('end-1c','\n= New section')
	assert not refs.tree.item('file0/target1','open')
	assert refs.tree.selection()==('file0/target1',)
	assert not outline.tree.item('file0/heading0','open')
	assert outline.tree.selection()==('file0/heading0',)
	assert outline.tree.item('file0/heading2','text')=='New section'


def test_unlabeled_equations_are_not_offered_or_automatically_labeled(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify unlabeled equations are not offered or automatically labeled.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tkinter import Toplevel
	source = '$x$\n$ y $'
	set_document(app, source)
	assert not app.rows
	messages = []
	monkeypatch.setattr('tyx.ui.app.messagebox.showinfo', lambda *a, **k: messages.append(a))
	app.pick_reference()
	assert messages
	assert not any(isinstance(widget, Toplevel) for widget in app.winfo_children())
	assert app.document.text == source
	assert not app.dock_host.panels['outline'].targets


def completion_draft(app: Application, source: str='$ x $') -> Any:
	"""Return the completion draft for the GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	source : str, optional
		Source text or source resource consumed by the operation.

	Returns
	-------
	object
		The completion draft for the GUI.
	"""
	set_document(app, source)
	app.deiconify()
	app.update()
	app.open_equation(app.document.index.equations[0])
	code = app.draft.code
	code.focus_force()
	code.mark_set('insert', '1.2')
	app.update()
	return code, code.completion


def type_completion(app: Application, code: Any, text: str) -> None:
	"""Return the type completion for the GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	code : object
		Source code to inspect, translate or render.
	text : str
		Text to inspect, display or transform.
	"""
	for char in text:
		code.event_generate('<KeyPress>', keysym='backslash' if char == '\\' else char)
		code.event_generate('<KeyRelease>', keysym='backslash' if char == '\\' else char)
		app.update()


def test_equation_completion_filters_accepts_and_undoes(app: Application) -> None:
	"""Verify equation completion filters accepts and undoes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	code, completion = completion_draft(app)
	type_completion(app, code, '\\')
	assert completion.popup is None
	type_completion(app, code, 'a')
	initial = completion.matches
	assert completion.popup is not None
	type_completion(app, code, 'l')
	assert set(completion.matches) < set(initial)
	code.event_generate('<KeyPress>', keysym='BackSpace')
	code.event_generate('<KeyRelease>', keysym='BackSpace')
	app.update()
	assert completion.matches == initial
	type_completion(app, code, 'lpha')
	assert app.focus_get() == code
	code.event_generate('<KeyPress>', keysym='Tab')
	app.update()
	assert code.get('1.0', 'end-1c') == '$ αx $'
	assert app.document.text == '$ x $'
	assert completion.popup is None
	code.edit_undo()
	assert code.get('1.0', 'end-1c') == '$ \\alphax $'
	code.edit_redo()
	assert code.get('1.0', 'end-1c') == '$ αx $'


def test_completion_escape_unknown_prefix_navigation_and_mouse(app: Application) -> None:
	"""Verify completion escape unknown prefix navigation and mouse.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	code, completion = completion_draft(app)
	type_completion(app, code, '\\a')
	code.event_generate('<KeyPress>', keysym='Down')
	assert completion.tree.selection() == ('1',)
	chosen = completion.matches[1][1]
	code.event_generate('<KeyPress>', keysym='Return')
	app.update()
	assert code.get('1.0', 'end-1c') == '$ '+chosen+'x $'
	type_completion(app, code, '\\a')
	code.event_generate('<KeyPress>', keysym='Escape')
	app.update()
	assert completion.popup is None and app.draft is not None
	type_completion(app, code, 'zzzzzz')
	assert completion.popup is None
	code.event_generate('<KeyPress>', keysym='Escape')
	app.update()
	assert app.draft is None
	code, completion = completion_draft(app, '$x$')
	code.mark_set('insert', '1.1')
	type_completion(app, code, '\\alpha')
	row = completion.tree.bbox('0')
	completion.tree.event_generate('<Button-1>', x=row[0]+10, y=row[1]+5)
	app.update()
	assert code.get('1.0', 'end-1c') == '$αx$'
	assert completion.popup is None


def test_completion_destroy_and_combining_supplementary_unicode(app: Application) -> None:
	"""Verify completion destroy and combining supplementary unicode.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	code, completion = completion_draft(app)
	for command, expected in [('\\bfA', '𝐀'), ('\\hat', '̂')]:
		code.delete('1.0', 'end')
		code.insert('1.0', '$ '+command+' $')
		code.mark_set('insert', '1.'+str(2+len(command)))
		app.update()
		completion.update()
		completion.accept()
		assert code.get('1.0', 'end-1c') == '$ '+expected+' $'
	code.insert('insert', '\\a')
	app.update()
	completion.update()
	assert completion.popup is not None
	popup = completion.popup
	app.cancel_equation()
	app.update()
	assert not popup.winfo_exists()


def test_loading_and_refresh_have_no_progress_dialog(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify loading and refresh have no progress dialog.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import tkinter as tk
	path = tmp_path / 'loading.typ'
	path.write_text('$ x $ and $ y $')
	monkeypatch.setattr(app.renderer, 'poll', lambda: None)
	app.load_path(path)
	assert app.renderer.pending
	assert not any(isinstance(child, tk.Toplevel) for child in app.winfo_children())
	heartbeats = []
	app.after(0, lambda: heartbeats.append(True))
	app.update()
	assert heartbeats
	app.refresh_images()
	assert app.renderer.pending
	assert not any(isinstance(child, tk.Toplevel) for child in app.winfo_children())
	assert not app.document.dirty


def test_cached_equation_updates_yield_between_batches(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify cached equation updates yield between batches.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from itertools import count
	from tyx.services.rendering import Result
	set_document(app, ' '.join(f'$ x_{i} $' for i in range(20)))
	for _, key, _ in app.preview_bindings:
		app.renderer.cache[key] = Result(key, error='Controlled preview error')
	monkeypatch.setattr(app.renderer, 'poll', lambda: None)
	clock = count(0, .005)
	monkeypatch.setattr('tyx.ui.preview.controller.perf_counter', lambda: next(clock))
	app.after_cancel(app.poll_id)
	app.poll()
	assert 0 < sum(card.populated for card in app.preview_bindings) < len(app.preview_bindings)
	for _ in range(25):
		app.after_cancel(app.poll_id)
		app.poll()
	assert all(card.populated for card in app.preview_bindings)


def test_switching_documents_skips_cross_document_diff(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify switching documents skips cross document diff.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.editor import text as editor
	set_document(app, 'Long repetitive prose. ' * 1000 + '$x$')
	original = editor.changed_opcodes
	calls = []
	def track(before: Any, after: Any) -> Iterator[Any]:
		"""Return the track for the GUI.

		Parameters
		----------
		before : object
			State or source content captured before the change.
		after : object
			State or source content expected after the change.

		Yields
		------
		object
			The track for the GUI.
		"""
		calls.append((len(before), len(after)))
		yield from original(before, after)
	monkeypatch.setattr(editor, 'changed_opcodes', track)
	set_document(app, 'Different repetitive prose. ' * 1000 + '$y$')
	assert not calls
	app.document.replace(0, 0, '!')
	app.changed(1)
	assert not calls  # Ordinary prose now bypasses token diffing too.
	app.document.replace(0, 0, "$q$ ")
	app.changed(4)
	assert calls


def test_editor_background_updates_recursive_fields_and_persists(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify editor background updates recursive fields and persists.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.settings.preferences import Preferences
	default = Preferences.DEFAULT_EDITOR_BACKGROUND
	assert app.editor.cget('background') == default
	source = '#figure(caption: [Caption $x$])[Body $ y $] <fig>'
	set_document(app, source)
	app.open_component(app.document.index.figures[0].span)
	figure = app.draft
	assert figure.caption.editor.cget('background') == default
	assert figure.body.editor.cget('background') == default
	figure.caption.open_equation(figure.caption.document.index.equations[0])
	equation = figure.caption.draft
	assert equation.code.cget('background') == default
	monkeypatch.setattr('tyx.ui.dialogs.prompts.colorchooser.askcolor', lambda **kw: ((238, 221, 204), '#eeddcc'))
	app.choose_editor_background()
	for widget in (app.editor, figure.caption.editor, figure.body.editor, equation.code):
		assert widget.cget('background') == '#eeddcc'
	assert app.draft is figure and figure.caption.draft is equation
	assert app.document.text == source and not app.document.dirty
	assert Preferences(app.preferences.path).editor_background == '#eeddcc'
	app.toolbar_display.set('icons')
	app.configure_toolbar()
	assert Preferences(app.preferences.path).editor_background == '#eeddcc'
	figure.body.open_equation(figure.body.document.index.equations[0])
	assert figure.body.draft.code.cget('background') == '#eeddcc'
	app.configure_editor_background(default)
	assert figure.body.draft.code.cget('background') == default
	assert Preferences(app.preferences.path).editor_background == default


def test_background_chooser_cancel_preserves_settings(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify background chooser cancel preserves settings.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	before = app.editor_background
	monkeypatch.setattr('tyx.ui.dialogs.prompts.colorchooser.askcolor', lambda **kw: (None, None))
	app.choose_editor_background()
	assert app.editor_background == before
	assert not app.preferences.path.exists()


def custom_dialog(app: Application, tmp_path: Path, **options: Any) -> Any:
	"""Return the custom dialog for the GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	**options : dict, optional
		Additional keyword options supplied to the underlying operation.

	Returns
	-------
	object
		The custom dialog for the GUI.
	"""
	from tyx.ui.dialogs.files import FileDialog
	dialog = FileDialog(app, initialdir=tmp_path, **options)
	wait_for(app, lambda: not dialog.busy)
	return dialog


def test_custom_file_dialog_navigation_filter_and_sort(app: Application, tmp_path: Path) -> None:
	"""Verify custom file dialog navigation filter and sort.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path/'Subfolder').mkdir()
	(tmp_path/'small.typ').write_text('x')
	(tmp_path/'large.typ').write_text('x'*400)
	(tmp_path/'image.png').write_bytes(b'png')
	(tmp_path/'.hidden.typ').write_text('x')
	dialog = custom_dialog(app, tmp_path, filetypes=[('Typst', '*.typ'), ('All files', '*')])
	assert {entry.path.name for entry in dialog.entries.values()} == {'Subfolder', 'small.typ', 'large.typ'}
	dialog.sort('size')
	rows = dialog.tree.get_children()
	assert [dialog.entries[row].path.name for row in rows] == ['Subfolder', 'small.typ', 'large.typ']
	dialog.filter.current(1)
	dialog.refresh()
	wait_for(app, lambda: not dialog.busy)
	assert 'image.png' in {entry.path.name for entry in dialog.entries.values()}
	dialog.show_hidden.set(True)
	dialog.refresh()
	wait_for(app, lambda: not dialog.busy)
	assert '.hidden.typ' in {entry.path.name for entry in dialog.entries.values()}
	dialog.path_text.set('Subfolder/..')
	dialog.enter_path()
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == tmp_path
	dialog.navigate(tmp_path/'Subfolder')
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == tmp_path/'Subfolder'
	dialog.back()
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == tmp_path
	dialog.forward()
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == tmp_path/'Subfolder'
	dialog.up()
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == tmp_path
	dialog.navigate(tmp_path/'does-not-exist')
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == tmp_path
	assert 'Cannot read folder' in dialog.status.get()
	dialog.cancel()
	assert dialog.result == ''


def test_custom_file_dialog_open_validation_and_folder_activation(app: Application, tmp_path: Path) -> None:
	"""Verify custom file dialog open validation and folder activation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path/'Subfolder').mkdir()
	path = tmp_path/'Subfolder'/'notes.typ'
	path.write_text('= Heading')
	dialog = custom_dialog(app, tmp_path)
	dialog.filename.set('missing.typ')
	dialog.accept()
	assert dialog.winfo_exists() and 'does not exist' in dialog.status.get()
	row = next(row for row, entry in dialog.entries.items() if entry.directory)
	dialog.tree.selection_set(row)
	dialog.activate()
	wait_for(app, lambda: not dialog.busy)
	assert dialog.directory == path.parent
	row = next(row for row, entry in dialog.entries.items() if not entry.directory)
	dialog.tree.selection_set(row)
	dialog.select_file()
	assert dialog.filename.get() == 'notes.typ'
	dialog.accept()
	assert dialog.result == str(path)


def test_custom_save_extension_overwrite_and_new_folder(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify custom save extension overwrite and new folder.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path = tmp_path/'report.typ'
	path.write_text('Original')
	dialog = custom_dialog(app, tmp_path, save=True, defaultextension='.typ')
	monkeypatch.setattr('tyx.ui.dialogs.files.simpledialog.askstring', lambda *a, **kw: 'New folder')
	dialog.new_folder()
	wait_for(app, lambda: not dialog.busy)
	assert (tmp_path/'New folder').is_dir()
	dialog.filename.set('missing/new')
	dialog.accept()
	assert 'does not exist' in dialog.status.get()
	dialog.filename.set('report')
	monkeypatch.setattr('tyx.ui.dialogs.files.messagebox.askyesno', lambda *a, **kw: False)
	dialog.accept()
	assert dialog.winfo_exists() and path.read_text() == 'Original'
	monkeypatch.setattr('tyx.ui.dialogs.files.messagebox.askyesno', lambda *a, **kw: True)
	dialog.accept()
	assert dialog.result == str(path)
	assert path.read_text() == 'Original'  # Choosing a path never writes it.
	dialog = custom_dialog(app, tmp_path, save=True, defaultextension='.pdf', initialfile='output')
	dialog.accept()
	assert dialog.result == str(tmp_path/'output.pdf')


def test_custom_dialog_background_listing_and_cancel(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify custom dialog background listing and cancel.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from concurrent.futures import Future
	from tyx.ui.dialogs.files import FileDialog
	future = Future()
	def submit(pool: Any,job: Any,*args: Any,**kwargs: Any) -> Any:
		"""Submit the GUI.

		Parameters
		----------
		pool : object
			Test case pool supplied to this regression check.
		job : object
			Description of the queued background operation.
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if job is __import__('tyx.ui.dialogs.files',fromlist=['scan_directory']).scan_directory:return future
		ready=Future();ready.set_result([]);return ready
	monkeypatch.setattr('tyx.ui.dialogs.files.ThreadPoolExecutor.submit',submit)
	dialog = FileDialog(app, initialdir=tmp_path)
	assert dialog.busy and dialog.primary.instate(['disabled'])
	heartbeats = []
	app.after(0, lambda: heartbeats.append(True))
	app.update()
	assert heartbeats
	dialog.cancel()
	assert dialog.result == ''
	future.set_result([])
	app.update()  # No callback may try to update the destroyed dialog.


def test_app_uses_custom_dialog_for_open_save(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify app uses custom dialog for open save.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.dialogs import files as file_dialogs
	assert __import__('tyx.ui.app', fromlist=['filedialog']).filedialog is file_dialogs
	path = tmp_path/'notes.typ'
	path.write_text('= Custom dialog test')
	calls = []
	def open_path(**options: Any) -> Any:
		"""Open the path.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		calls.append(options)
		return str(path)
	monkeypatch.setattr(file_dialogs, 'askopenfilename', open_path)
	app.open()
	assert app.document.path == path
	monkeypatch.setattr(file_dialogs, 'asksaveasfilename', lambda **kw: (calls.append(kw) or str(tmp_path/'saved.typ')))
	assert app.save_as()
	assert (tmp_path/'saved.typ').read_text() == '= Custom dialog test'
	monkeypatch.setattr(file_dialogs, 'askopenfilename', lambda **kw: (calls.append(kw) or ''))
	assert not hasattr(app,"insert_figure")
	monkeypatch.setattr(file_dialogs, 'asksaveasfilename', lambda **kw: (calls.append(kw) or ''))
	assert not hasattr(app, "export_pdf")
	assert [call['title'] for call in calls] == ['Open document', 'Save Typst document']


def test_custom_dialog_show_centers_on_screen_and_cancels(app: Application, tmp_path: Path) -> None:
	"""Verify custom dialog show centers on screen and cancels.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	app.deiconify()
	app.update()
	dialog = custom_dialog(app, tmp_path)
	geometry = []
	def check_and_cancel() -> None:
		"""Check the and cancel."""
		geometry.append((dialog.winfo_rootx(), dialog.winfo_rooty(), dialog.winfo_width(), dialog.winfo_height()))
		dialog.cancel()
	dialog.after(100, check_and_cancel)
	assert dialog.show() == ''
	x, y, width, height = geometry[0]
	assert 0 <= x and x+width <= app.winfo_screenwidth()
	assert 0 <= y and y+height <= app.winfo_screenheight()
	assert app.grab_current() is None


def test_configured_command_folding_settings_and_source_preservation(app: Application) -> None:
	"""Verify configured command folding settings and source preservation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.settings.preferences import Preferences
	source = '$x$ Before #note(title:"Title")[Body] after'
	set_document(app, source)
	equation = app.editor.equation_widgets[0]
	assert not app.editor.command_widgets
	app.set_inline_commands(['#note'])
	assert len(app.editor.command_widgets) == 1
	assert app.editor.equation_widgets[0] is equation
	assert app.document.text == source and not app.document.dirty
	assert Preferences(app.preferences.path).inline_commands == ('note',)
	app.toolbar_display.set('text')
	app.configure_toolbar()
	app.configure_editor_background('#eeeedf')
	assert Preferences(app.preferences.path).inline_commands == ('note',)
	app.set_inline_commands([])
	assert not app.editor.command_widgets
	assert app.editor.equation_widgets[0] is equation
	assert app.document.text == source and not app.document.dirty


def test_inline_command_apply_cancel_arguments_and_undo(app: Application) -> None:
	"""Verify inline command apply cancel arguments and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.components.widgets import InlineCommand
	app.set_inline_commands(['note'])
	source = '#note(title:"Old")[Body]'
	set_document(app, source)
	app.open_component(app.document.index.components[0])
	draft = app.draft
	assert isinstance(draft, InlineCommand)
	draft.arguments_text.delete('1.0', 'end')
	draft.arguments_text.insert('1.0', 'title: "New", fill: blue, options: (1, 2)')
	draft.body.editor.insert('end-1c', ' changed')
	assert app.document.text == source
	draft.apply()
	assert app.draft is None
	assert app.document.index.custom_commands[0].arguments_value == 'title: "New", fill: blue, options: (1, 2)'
	assert '[Body changed]' in app.document.text
	app.undo()
	assert app.document.text == source
	app.open_component(app.document.index.components[0])
	app.draft.arguments_text.insert('end-1c', ' discarded')
	app.draft.body.editor.insert('end-1c', ' discarded')
	app.cancel_equation()
	assert app.document.text == source


def test_recursive_commands_figures_and_equations_share_staged_apply(app: Application) -> None:
	"""Verify recursive commands figures and equations share staged apply.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note', 'warning'])
	source = '#note(title:"Outer")[#figure(caption:[Caption #warning(title:"Inner")[Text $x$]])[Body]]'
	set_document(app, source)
	app.open_component(app.document.index.components[0])
	outer = app.draft
	assert len(outer.body.editor.figure_widgets) == 1
	outer.body.open_component(outer.body.document.index.components[0])
	figure = outer.body.draft
	assert len(figure.caption.editor.command_widgets) == 1
	figure.caption.open_component(figure.caption.document.index.components[0])
	inner = figure.caption.draft
	inner.arguments_text.delete('1.0', 'end')
	inner.arguments_text.insert('1.0', 'title: "Inner edited", width: 20pt')
	assert len(inner.body.editor.equation_widgets) == 1
	inner.body.open_equation(inner.body.document.index.equations[0])
	equation = inner.body.draft
	equation.code.delete('1.0', 'end')
	equation.code.insert('1.0', '$x^2$')
	equation.request_preview()
	wait_for(app, lambda: equation.key in app.renderer.cache)
	outer.apply()
	assert app.draft is None
	assert 'title: "Inner edited", width: 20pt' in app.document.text
	assert '$x^2$' in app.document.text
	app.undo()
	assert app.document.text == source


def test_command_arguments_menu_undo_and_current_background(app: Application) -> None:
	"""Verify command arguments menu undo and current background.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	app.set_inline_commands(['note'])
	set_document(app, '#note(title:"Title")[Body]')
	app.open_component(app.document.index.components[0])
	draft = app.draft
	draft.arguments_text.focus_force()
	app.update()
	draft.arguments_text.insert('end-1c', '!')
	draft.arguments_text.edit_separator()
	app.undo()
	assert draft.arguments_text.get('1.0', 'end-1c') == 'title:"Title"'
	app.redo()
	assert draft.arguments_text.get('1.0', 'end-1c') == 'title:"Title"!'
	app.configure_editor_background('#eeddcc')
	assert draft.arguments_text.cget('background') == '#eeddcc'
	assert draft.body.editor.cget('background') == '#eeddcc'


def test_command_configuration_does_not_discard_drafts_and_ui_validation(app: Application) -> None:
	"""Verify command configuration does not discard drafts and UI validation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	import tkinter as tk
	app.set_inline_commands(['note'])
	set_document(app, '#note(title:"Title")[Body]')
	app.open_component(app.document.index.components[0])
	draft = app.draft
	with pytest.raises(ValueError):
		app.set_inline_commands([])
	assert app.draft is draft and app.inline_commands == ('note',)
	app.cancel_equation()
	dialog = app.configure_inline_commands()
	def descendants(widget: tk.Widget) -> Iterator[Any]:
		"""Return the descendants for the GUI.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.

		Yields
		------
		object
			The descendants for the GUI.
		"""
		for child in widget.winfo_children():
			yield child
			yield from descendants(child)
	text = dialog.commands
	apply = next(widget for widget in descendants(dialog) if widget.winfo_class()=='TButton' and widget.cget('text')=='Apply')
	text.delete('1.0', 'end')
	text.insert('1.0', 'invalid name')
	apply.invoke()
	assert dialog.winfo_exists() and app.inline_commands == ('note',)
	text.delete('1.0', 'end')
	text.insert('1.0', 'note\nwarning-box')
	apply.invoke()
	assert dialog.winfo_exists()
	dialog.destroy()
	assert app.inline_commands == ('note', 'warning-box')


def test_command_body_indentation_width_and_nested_navigation(app: Application) -> None:
	"""Verify command body indentation width and nested navigation.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.components.layout import editor_content_width
	app.deiconify()
	app.set_inline_commands(['note'])
	source = '#note(title:"Title")[\n\tText\n\t$x$ <eq>\n]'
	set_document(app, source)
	app.open_component(app.document.index.components[0])
	draft = app.draft
	wait_for(app, lambda: abs(draft.winfo_width() - (editor_content_width(app.editor)-4)) <= 2)
	assert draft.body.document.text == 'Text\n$x$ <eq>'
	draft.apply()
	assert app.document.text == source
	app.navigate_source(source.index('Text'))
	assert app.draft is not None


def test_folded_blocks_have_palette_readonly_partitions_and_no_editor_chrome(app: Application) -> None:
	"""Verify folded blocks have palette readonly partitions and no editor chrome.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	import tkinter as tk
	from tyx.ui.editor.gutter import LineNumbers
	app.deiconify()
	app.set_inline_commands(['note'])
	source = '#note(title:"Literal $x$ @text")[Body $y$ #figure(caption:[Cap $z$])[#rect()] #render-me()]'
	set_document(app, source)
	block = app.editor.command_widgets[0]
	assert block.cget('background') == app.editor_colors['folded_background']
	assert int(block.cget('highlightthickness')) == 1 and block.cget('highlightbackground') == app.editor_colors['folded_border']
	assert block.indicator.cget('text') == '#note'
	assert block.upper.editor.get('1.0', 'end-1c') == 'title:"Literal $x$ @text"'
	assert block.divider.itemcget('divider', 'dash') == '4 3'
	assert len(block.lower.editor.figure_widgets) == 1
	for section in block.preview_sessions:
		assert section.editor.cget('background') == app.editor_colors['folded_background']
		assert section.editor.cget('state') == 'disabled'
	def descendants(widget: tk.Widget) -> Iterator[Any]:
		"""Return the descendants for the GUI.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.

		Yields
		------
		object
			The descendants for the GUI.
		"""
		for child in widget.winfo_children():
			yield child
			yield from descendants(child)
	assert not any(isinstance(widget, LineNumbers) or widget.winfo_class() in ('TButton', 'TScrollbar') for widget in descendants(block))
	wait_for(app, lambda: block.lower.failed and all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	cards = [card for session in app.render_sessions() for card in session.preview_bindings]
	assert len(cards) == 4  # Failed command plus recursive math/figure fallback previews.
	assert all(str(card.widget.cget('image')) for card in cards if card is not block.preview_binding)
	assert '#render-me' in block.render_request.equation
	position = block.lower.editor.widget_index(block.lower.document.text.index('#render-me'))
	assert 'typst_command' in block.lower.editor.tag_names(position)
	before = block.lower.document.text
	block.lower.editor.insert('1.0', 'Must not appear')
	block.lower.editor.delete('1.0', 'end')
	block.lower.editor.replace('1.0', 'end', 'Must not appear')
	app.clipboard_clear()
	app.clipboard_append('Must not appear')
	block.lower.editor.event_generate('<<Paste>>')
	assert block.lower.document.text == before
	assert app.document.text == source and not app.document.dirty
	app.configure_editor_background('#eeddcc')
	assert block.lower.editor.cget('background') == app.editor_colors['folded_background']
	assert block.upper.editor.cget('background') == app.editor_colors['folded_background']


def test_folded_equation_images_survive_surrounding_typing(app: Application) -> None:
	"""Verify folded equation images survive surrounding typing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	source = '#figure(caption:[Caption $x$])[Body $y$]\nAfter'
	set_document(app, source)
	block = app.editor.figure_widgets[0]
	cards = [card for session in app.render_sessions() for card in session.preview_bindings]
	wait_for(app, lambda: all(card.populated for card in cards))
	images = [str(card.widget.cget('image')) for card in cards]
	keys = {card.key for card in cards}
	app.editor.insert('end-1c', ' typed prose')
	app.update()
	assert app.editor.figure_widgets[0] is block
	assert [str(card.widget.cget('image')) for card in cards] == images
	assert keys <= {key[0] for key in app.photos}
	for name in images:
		assert int(app.tk.call('image', 'width', name)) > 0


def test_folded_content_fits_full_height_and_click_opens_normal_editor(app: Application) -> None:
	"""Verify folded content fits full height and click opens normal editor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.ui.components.widgets import InlineFigure
	app.deiconify()
	caption = 'Wrapped caption words ' * 50
	body = '\n'.join('Body text line '+str(i) for i in range(18))
	source = f'#figure(caption:[{caption}])[{body}]'
	set_document(app, source)
	block = app.editor.figure_widgets[0]
	wait_for(app, lambda: block.upper.editor.yview() == (0.0, 1.0) and block.lower.editor.yview() == (0.0, 1.0))
	assert int(block.lower.editor.cget('height')) >= 18
	assert block.lower.document.text.endswith('line 17')
	block.indicator.event_generate('<Button-1>')
	app.update()
	assert isinstance(app.draft, InlineFigure)
	assert app.draft.caption.document.text == caption
	assert app.draft.body.document.text == body
	assert app.draft.body.editor.cget('state') == 'normal'
	app.cancel_equation()
	assert app.document.text == source


def test_wheel_over_folded_body_scrolls_containing_document(app: Application) -> None:
	"""Verify wheel over folded body scrolls containing document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, '#figure(caption:[Caption])[Body]\n'+'More text\n'*100)
	block = app.editor.figure_widgets[0]
	app.update()
	before = app.editor.yview()
	block.lower.editor.event_generate('<MouseWheel>', delta=-120)
	app.update()
	assert app.editor.yview() != before


def test_references_blocked_until_load_rendering_and_layout_finish(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify references blocked until load rendering and layout finish.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services.rendering import Result
	path = tmp_path/'loading.typ'
	path.write_text('$x$ <eq>\nSee @eq')
	monkeypatch.setattr(app.renderer, 'poll', lambda: None)
	app.load_path(path)
	assert not app.references_available()
	assert app.tree.instate(['disabled'])
	assert app.goto_button.instate(['disabled'])
	assert app.label_button.instate(['disabled'])
	assert app.toolbar_buttons['Reference'].instate(['disabled'])
	row = next(row for row, target in app.rows.items() if target.label.name=='eq')
	app.tree.selection_set(row)
	calls = []
	original = app.navigate_source
	monkeypatch.setattr(app, 'navigate_source', lambda *a, **kw: calls.append(a))
	assert app.goto_selected() == 'break'
	assert app.pick_reference() == 'break'
	app.label_selected()
	app.tree.event_generate('<Button-1>', x=20, y=20)
	app.update()
	assert not calls and app.draft is None
	assert not app.references_available()
	for _, key, _ in app.preview_bindings:
		app.renderer.cache[key] = Result(key, error='Controlled render error')
	app.after_cancel(app.poll_id)
	app.poll()
	wait_for(app, app.references_available)
	assert app.tree.instate(['!disabled']) and app.goto_button.instate(['!disabled'])
	app.tree.selection_set(row)
	app.goto_selected()
	assert calls
	monkeypatch.setattr(app, 'navigate_source', original)


def test_reference_access_recovers_for_empty_failed_and_replaced_loads(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify reference access recovers for empty failed and replaced loads.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services.rendering import Result
	monkeypatch.setattr(app.renderer, 'poll', lambda: None)
	pending = tmp_path/'pending.typ'
	pending.write_text('$x$ <eq>')
	plain = tmp_path/'plain.typ'
	plain.write_text('= Heading <heading>')
	app.load_path(pending)
	assert not app.references_available()
	app.load_path(plain)
	wait_for(app, app.references_available)
	assert app.document.path == plain
	monkeypatch.setattr('tyx.ui.app.messagebox.showerror', lambda *a, **kw: None)
	app.load_path(tmp_path/'missing.typ')
	wait_for(app, app.references_available)
	assert app.document.path == plain
	app.new()
	wait_for(app, app.references_available)
	assert app.document.text == ''


def test_projection_readiness_blocks_references_during_editor_rebuild(app: Application) -> None:
	"""Verify projection readiness blocks references during editor rebuild.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app, '= Heading <h>\nSee @h')
	assert app.references_available()
	app.editor._projection_ready = False
	assert not app.references_available()
	assert app.goto_selected() == 'break'
	app.editor.project()
	app.update_reference_access()
	assert app.references_available()


def test_native_text_selection_anchor_exists_after_projection_and_reference_jump(app: Application) -> None:
	"""Verify native text selection anchor exists after projection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	set_document(app, '#figure(caption:[Caption])[Body $x$ <eq>]\nSee @eq')
	callbacks = []
	app.report_callback_exception = lambda *error: callbacks.append(error)
	row = next(row for row, target in app.rows.items() if target.label.name=='eq')
	app.tree.selection_set(row)
	app.goto_selected()
	app.update()
	assert app.draft is not None
	for session in app.sessions():
		widget = session.editor
		anchor = app.tk.call('::tk::TextAnchor', widget._w)
		assert str(anchor) in widget.mark_names()
		assert widget.index(anchor)
		# Exercise Tk's native mouse-selection machinery through the proxy.
		widget.event_generate('<Button-1>', x=8, y=8)
		widget.event_generate('<ButtonRelease-1>', x=8, y=8)
	app.update()
	assert not callbacks


def test_refresh_images_disables_references_until_new_previews_are_ready(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify refresh images disables references until new previews are ready.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services.rendering import Result
	set_document(app, '$x$ <eq>')
	monkeypatch.setattr(app.renderer, 'poll', lambda: None)
	app.refresh_images()
	assert not app.references_available()
	for _, key, _ in app.preview_bindings:
		app.renderer.cache[key] = Result(key, error='Controlled render error')
	app.after_cancel(app.poll_id)
	app.poll()
	wait_for(app, app.references_available)


def test_offscreen_folded_text_has_real_width_and_stable_scroll_geometry(app: Application, tmp_path: Path) -> None:
	"""Verify offscreen folded text has real width and stable scroll geometry.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	app.deiconify()
	app.set_inline_commands(['note'])
	body = '\n'.join('Body text with words for wrapping. '*5 for _ in range(70))
	path = tmp_path/'tall-blocks.typ'
	path.write_text('\n'.join(f'#note(title:"Block {i}")[{body}]' for i in range(6)))
	app.load_path(path)
	wait_for(app, app.references_available)
	blocks = list(app.editor.command_widgets)
	assert any(not block.winfo_ismapped() for block in blocks)
	for block in blocks:
		assert block.lower.editor.winfo_width() == block.lower.target_width
		assert block.lower.target_width > 200
		assert block.winfo_reqheight() < 5000
	original = [(block.winfo_reqheight(), block.upper.editor.winfo_height(), block.lower.editor.winfo_height()) for block in blocks]
	for position in (.25, .75, .1, .95, .4, 0):
		app.editor.yview_moveto(position)
		app.update()
		assert [(block.winfo_reqheight(), block.upper.editor.winfo_height(), block.lower.editor.winfo_height()) for block in blocks] == original
	assert app.document.text == path.read_text() and not app.document.dirty


def test_scroll_repaint_coalesces_and_clips_to_visible_viewport(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify scroll repaint coalesces and clips to visible viewport.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.editor import painting
	import tkinter as tk
	app.deiconify()
	set_document(app, '#figure(caption:[Caption $x$])[Body\n'+'Text line\n'*80+']\nAfter\n'+'More text\n'*50)
	cards = [card for session in app.render_sessions() for card in session.preview_bindings]
	wait_for(app, lambda: all(card.populated for card in cards))
	app.update()
	block = app.editor.figure_widgets[0]
	popup = tk.Toplevel(app.editor)
	popup.geometry(f"80x40+{app.editor.winfo_rootx()+20}+{app.editor.winfo_rooty()+20}")
	app.update()
	images = [str(card.widget.cget('image')) for card in cards]
	calls = []
	original = painting.expose
	def record(widget: tk.Widget, box: Any) -> None:
		"""Record the GUI.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		box : object
			Test case box supplied to this regression check.
		"""
		calls.append((widget, box))
		original(widget, box)
	monkeypatch.setattr(painting, 'expose', record)
	app.editor.yview_moveto(.02)
	timer = app.editor.viewport_paint.timer
	assert timer is not None
	app.editor.yview_moveto(.04)
	assert app.editor.viewport_paint.timer == timer
	app.editor.yview_moveto(.06)
	assert app.editor.viewport_paint.timer == timer
	app.update()
	assert app.editor.viewport_paint.timer is None
	assert calls
	viewport = painting.bounds(app.editor)
	for widget, box in calls:
		assert widget.winfo_toplevel() is not popup
		assert viewport[0] <= box[0] < box[2] <= viewport[2]
		assert viewport[1] <= box[1] < box[3] <= viewport[3]
	assert app.editor.figure_widgets[0] is block
	assert [str(card.widget.cget('image')) for card in cards] == images
	assert not app.document.dirty
	popup.destroy()


def test_custom_arguments_editor_clear_add_multiline_and_undo(app: Application) -> None:
	"""Verify custom arguments editor clear add multiline and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	app.set_inline_commands(['note'])
	source = '#note /*keep*/ (\n\t1, title: "Original", fill: blue,\n)[Body] <box>'
	set_document(app, source)
	app.open_component(app.document.index.components[0])
	draft = app.draft
	assert draft.arguments_text.get('1.0', 'end-1c') == '1, title: "Original", fill: blue,'
	draft.apply()
	assert app.document.text == source
	app.open_component(app.document.index.components[0])
	draft = app.draft
	draft.arguments_text.delete('1.0', 'end')
	draft.body.editor.insert('end-1c', ' changed')
	draft.apply()
	assert app.draft is None
	assert app.document.text == '#note /*keep*/ [Body changed] <box>'
	assert app.document.index.custom_commands[0].argument_group is None
	app.undo()
	assert app.document.text == source
	app.redo()
	app.open_component(app.document.index.components[0])
	app.draft.arguments_text.insert('1.0', '2, title: compute("New"), options: (1, 2)')
	app.draft.apply()
	assert '#note(2, title: compute("New"), options: (1, 2)) /*keep*/ [Body changed]' in app.document.text


def test_invalid_argument_draft_remains_open_and_cancel_is_lossless(app: Application) -> None:
	"""Verify invalid argument draft remains open and cancel is lossless.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note'])
	source = '#note[Body]'
	set_document(app, source)
	app.open_component(app.document.index.components[0])
	draft = app.draft
	draft.arguments_text.insert('1.0', 'value: (1, 2]')
	draft.apply()
	assert app.draft is draft and app.document.text == source
	assert 'argument' in app.status.get().lower()
	draft.cancel()
	assert app.document.text == source


def test_argument_code_highlighting_respects_quoted_strings(app: Application) -> None:
	"""Verify argument code highlighting respects quoted strings.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note'])
	set_document(app, '#note(title: "#not-a-command", content: [#strong[Text]])[Body]')
	app.open_component(app.document.index.components[0])
	widget = app.draft.arguments_text
	text = widget.get('1.0', 'end-1c')
	assert 'typst_command' not in widget.tag_names('1.0+'+str(text.index('#not'))+'c')
	assert 'typst_command' in widget.tag_names('1.0+'+str(text.index('#strong'))+'c')


def test_reference_navigation_selects_code_inside_indented_arguments(app: Application) -> None:
	"""Verify reference navigation selects code inside indented arguments.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	app.set_inline_commands(['note'])
	source = '#note(\n\ttitle: "Text",\n\tcontent: [Argument $x$ <eq>],\n)[Body]'
	set_document(app, source)
	offset = source.index('$x$')
	app.navigate_source(offset, offset+3)
	assert app.draft is not None
	widget = app.draft.arguments_text
	assert widget.get('sel.first', 'sel.last') == '$x$'
	assert app.document.text == source


def test_reference_navigation_uses_dedented_body_offsets(app: Application) -> None:
	"""Verify reference navigation uses dedented body offsets.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify()
	app.set_inline_commands(['note'])
	source = '#note[\n\tBody text\n\t$x$ <eq>\n]'
	set_document(app, source)
	offset = source.index('$x$')
	app.navigate_source(offset)
	body = app.draft.body
	assert body.editor.source_offset('insert') == body.document.text.index('$x$')
