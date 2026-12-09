"""Formatting waits for a real typing pause while text remains interactive."""
from __future__ import annotations
import time
from typing import Any, TYPE_CHECKING
import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark

if TYPE_CHECKING:
	from tyx.ui.app import Application


def pump(app: Application, seconds: float) -> None:
	"""Return the pump for the formatting debounce GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	seconds : float
		Test case seconds supplied to this regression check.
	"""
	end=time.monotonic()+seconds
	while time.monotonic()<end:app.update();time.sleep(.01)


def test_formatting_restarts_on_each_edit_and_retains_selection(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify formatting restarts on each edit and retains selection.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app,'#let value = "before after"\n```python\nvalue = 1\n```');app.deiconify();app.update()
	formatting=app.editor.formatting;calls=[];apply=formatting.apply
	def record() -> None:
		"""Record the formatting debounce GUI."""
		calls.append(app.document.text);apply()
	monkeypatch.setattr(formatting,'apply',record)
	for value in 'typing':
		position=app.document.text.index('after');app.editor.insert(app.editor.widget_index(position),value);app.update()
	assert 'typingafter' in app.document.text and not calls
	pump(app,.22);assert not calls
	position=app.document.text.index('value = 1')+2;app.editor.insert(app.editor.widget_index(position),'X');app.update()
	pump(app,.22);assert not calls
	app.editor.tag_add('sel','1.0','1.4');selection=app.editor.selection();cursor=app.editor.source_offset('insert')
	wait_for(app,lambda:len(calls)==1)
	assert calls==[app.document.text] and app.editor.selection()==selection and app.editor.source_offset('insert')==cursor
	assert 'raw_block' in app.editor.tag_names(app.editor.widget_index(position))


def test_pending_formatting_uses_latest_source_in_both_views_and_cancels_on_close(app: Application) -> None:
	"""Verify pending formatting uses latest source in both views.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#let value = "text"');app.deiconify();app.update();first=app.active_view
	app.workspace.split('horizontal');second=app.active_view;app.update()
	for value in '123':second.editor.insert(second.editor.widget_index(second.document.text.index('text')),value);app.update()
	assert first.editor._source==second.editor._source==app.document.text
	assert first.editor.formatting.timer is not None and second.editor.formatting.timer is not None
	wait_for(app,lambda:first.editor.formatting.timer is None and second.editor.formatting.timer is None)
	second.editor.insert('end-1c','x');timer=second.editor.formatting.timer;assert timer is not None
	app.workspace.close_view(second);app.update()
	assert timer not in app.tk.splitlist(app.tk.call('after','info'))


def test_argument_field_waits_through_idle_turns_before_parsing(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify argument field waits through idle turns before parsing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.components import arguments
	app.set_inline_commands(['note']);set_document(app,'#note(title:"T")[Body]');app.open_component(app.document.index.components[0]);app.deiconify();app.update()
	block=app.draft;calls=[];index=arguments.Index
	def parse(*args: Any,**kwargs: Any) -> Any:
		"""Parse the formatting debounce GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		calls.append(1);return index(*args,**kwargs)
	monkeypatch.setattr(arguments,'Index',parse)
	for value in 'typing':block.arguments_text.insert('end-1c',value);app.update()
	assert not calls
	wait_for(app,lambda:bool(calls));assert calls==[1]


def test_typing_updates_titles_only_when_the_visible_dirty_state_changes(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify typing updates titles only when the visible dirty state changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	set_document(app,'Saved text');app.document.saved=app.document.text;app.update_tab_titles()
	calls=[];update=app.update_tab_titles
	def record() -> None:
		"""Record the formatting debounce GUI."""
		calls.append(1);update()
	monkeypatch.setattr(app,'update_tab_titles',record)
	for value in 'typing':app.editor.insert('end-1c',value)
	assert calls==[1] and app.document.dirty
	app.undo();assert not app.document.dirty and calls==[1,1]
