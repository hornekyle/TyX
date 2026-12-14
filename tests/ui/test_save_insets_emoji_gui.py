"""Save staged inset source directly and complete Typst emoji in all editors."""
from __future__ import annotations
from pathlib import Path
from typing import Any, TYPE_CHECKING
import pytest
from tests.ui.test_gui import app, set_document, wait_for
from tests.ui.test_gui import pytestmark
from tests.services.test_typz import make_archive
from tyx.ui.dialogs import files as file_dialogs
from tyx.ui.editor import editing
from tyx.services.typz import zipfile

if TYPE_CHECKING:
	from tyx.ui.app import Application


def reject_confirmation(*args: Any, **kwargs: Any) -> None:
	"""Fail if a save action asks whether inset edits should be kept.

	Parameters
	----------
	*args : object
		Unexpected confirmation arguments.
	**kwargs : object
		Unexpected confirmation options.
	"""
	pytest.fail('Saving must keep inset edits without confirmation')


def test_ctrl_save_commits_equation_before_preview_is_ready(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Keep staged equation source on Ctrl+S without waiting for rendering.

	Parameters
	----------
	app : Application
		Isolated application instance.
	tmp_path : Path
		Temporary save directory.
	monkeypatch : pytest.MonkeyPatch
		Patch confirmation and rendering callbacks.
	"""
	path = tmp_path/'saved.typ'
	set_document(app, 'Before $x$ after')
	assert app.save_to(path)
	app.deiconify();app.open_equation(app.document.index.equations[0]);app.update()
	draft = app.draft
	draft.code.delete('1.0', 'end');draft.code.insert('1.0', '$new$')
	monkeypatch.setattr(app, 'render_result', lambda *args: None)
	draft.apply()
	assert app.draft is draft  # Manual Apply still requires its preview.
	monkeypatch.setattr(editing.messagebox, 'askyesnocancel', reject_confirmation)
	draft.code.focus_force();app.update()
	draft.code.event_generate('<Control-s>');app.update()
	assert app.draft is None
	assert path.read_text() == 'Before $new$ after'
	assert not app.document.dirty


def test_save_as_applies_nested_insets(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Commit nested equation edits along with their parent figure on Save As.

	Parameters
	----------
	app : Application
		Isolated application instance.
	tmp_path : Path
		Temporary save directory.
	monkeypatch : pytest.MonkeyPatch
		Replace save dialogs and confirmation callbacks.
	"""
	set_document(app, '#figure(caption: [Caption $x$])[Body] <fig>')
	app.open_component(app.document.index.figures[0].span)
	outer = app.draft
	outer.body.editor.insert('end-1c', ' changed')
	outer.caption.open_equation(outer.caption.document.index.equations[0])
	outer.caption.draft.code.delete('1.0', 'end');outer.caption.draft.code.insert('1.0', '$y$')
	path = tmp_path/'nested.typ'
	monkeypatch.setattr(editing.messagebox, 'askyesnocancel', reject_confirmation)
	monkeypatch.setattr(file_dialogs, 'asksaveasfilename', lambda **kwargs: str(path))
	assert app.save_as()
	assert app.draft is None
	assert 'Caption $y$' in path.read_text() and 'Body changed' in path.read_text()


def test_save_collects_draft_in_another_view(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Save edits staged in a sibling view of the same document.

	Parameters
	----------
	app : Application
		Isolated application instance.
	tmp_path : Path
		Temporary save directory.
	monkeypatch : pytest.MonkeyPatch
		Reject inset confirmation dialogs.
	"""
	set_document(app, '$x$');path = tmp_path/'split.typ';assert app.save_to(path)
	first = app.active_view;app.workspace.split('horizontal');second = app.active_view
	second.open_equation(second.document.index.equations[0])
	second.draft.code.delete('1.0', 'end');second.draft.code.insert('1.0', '$z$')
	app.workspace.focus(first)
	monkeypatch.setattr(editing.messagebox, 'askyesnocancel', reject_confirmation)
	assert app.save()
	assert second.draft is None and path.read_text() == '$z$'


def test_archive_save_applies_member_draft(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Apply archive member insets before replacing the archive on disk.

	Parameters
	----------
	app : Application
		Isolated application instance.
	tmp_path : Path
		Temporary archive directory.
	monkeypatch : pytest.MonkeyPatch
		Reject inset confirmation dialogs.
	"""
	path = tmp_path/'sample.typz';make_archive(path);app.open_path(path)
	wait_for(app, lambda: app.active_tab.session.archive is not None)
	app.open_equation(app.document.index.equations[0])
	app.draft.code.delete('1.0', 'end');app.draft.code.insert('1.0', '$changed$')
	monkeypatch.setattr(editing.messagebox, 'askyesnocancel', reject_confirmation)
	assert app.save()
	with zipfile.ZipFile(path) as archive:
		assert b'$changed$' in archive.read('chapters/main.typ')


def test_non_save_action_keeps_confirmation(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Allow cancelling a non-save transition without losing an inset draft.

	Parameters
	----------
	app : Application
		Isolated application instance.
	monkeypatch : pytest.MonkeyPatch
		Simulate cancelling the confirmation.
	"""
	set_document(app, '$x$');app.open_equation(app.document.index.equations[0]);draft = app.draft
	monkeypatch.setattr(editing.messagebox, 'askyesnocancel', lambda *args, **kwargs: None)
	assert not app.finish_draft()
	assert app.draft is draft


@pytest.mark.parametrize('target', ['document', 'markdown', 'source', 'equation', 'caption', 'body', 'arguments'])
def test_emoji_completion_uses_symbol_controls(app: Application, tmp_path: Path, target: str) -> None:
	"""Accept, undo and dismiss emoji completion in each editable surface.

	Parameters
	----------
	app : Application
		Isolated application instance.
	tmp_path : Path
		Temporary Markdown directory.
	target : str
		Editor surface under test.
	"""
	app.deiconify()
	if target == 'markdown':
		path = tmp_path/'notes.md';path.write_text('');app.open_path(path);text = app.editor
	elif target == 'equation':
		set_document(app, '$x$');app.open_equation(app.document.index.equations[0]);text = app.draft.code
	elif target in ('caption', 'body', 'arguments'):
		set_document(app, '#figure(caption: [Caption])[Body] <fig>');app.open_component(app.document.index.figures[0].span)
		text = app.draft.arguments_text if target == 'arguments' else getattr(app.draft, target).editor
	else:
		set_document(app, '')
		if target == 'source':app.source_mode.set(True);app.toggle_source()
		text = app.editor
	text.focus_force();text.mark_set('insert', 'end-1c');text.insert('insert', ' ');app.update()
	completion = text.emoji_completion
	for char in ':face.smile':
		key = {':': 'colon', '.': 'period'}.get(char, char)
		text.event_generate('<KeyPress>', keysym=key);text.event_generate('<KeyRelease>', keysym=key);app.update()
	assert completion.popup is not None
	assert text.completion.popup is None
	assert app.focus_get() == text
	assert (':face.smile', '😄') in completion.matches
	text.event_generate('<KeyPress>', keysym='Down');app.update()
	assert completion.tree.selection() == ('1',)
	text.event_generate('<KeyPress>', keysym='Up');app.update()
	assert completion.matches[0] == (':face.smile', '😄')
	text.event_generate('<KeyPress>', keysym='Tab');app.update()
	assert text.get('1.0', 'end-1c').endswith(' 😄')
	assert completion.popup is None
	if hasattr(text, 'source_offset'):text.app.undo()
	else:text.edit_undo()
	app.update()
	assert text.get('1.0', 'end-1c').endswith(' :face.smile')
	completion.update();assert completion.popup is not None
	text.event_generate('<KeyPress>', keysym='Escape');app.update()
	assert completion.popup is None


def test_save_all_applies_drafts_in_multiple_documents(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Keep each document's inset edits during Save All without confirmation.

	Parameters
	----------
	app : Application
		Isolated application instance.
	tmp_path : Path
		Temporary document directory.
	monkeypatch : pytest.MonkeyPatch
		Reject inset confirmation dialogs.
	"""
	owners = []
	for number in range(2):
		path = tmp_path/f'doc{number}.typ';path.write_text('$x$')
		owner = app.open_path(path);owners.append(owner)
		owner.open_equation(owner.document.index.equations[0])
		owner.draft.code.delete('1.0', 'end');owner.draft.code.insert('1.0', f'$value{number}$')
	monkeypatch.setattr(editing.messagebox, 'askyesnocancel', reject_confirmation)
	assert app.save_all()
	for number, owner in enumerate(owners):
		assert owner.draft is None
		assert owner.document.path.read_text() == f'$value{number}$'
