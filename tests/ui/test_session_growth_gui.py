"""Session-length regressions: stable widgets, callbacks, and no-op refreshes."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from types import SimpleNamespace
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.dialogs.preferences import PreferencesDialog


def test_repeated_equation_errors_reuse_one_callback(app: Application) -> None:
	"""Verify repeated equation errors reuse one callback.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Before $x$ after')
	label=app.preview_bindings[0].widget
	result=SimpleNamespace(error='Undefined symbol',png=None,key=None)
	app.show_equation_result(label,result,app.active_view)
	commands=tuple(label._tclCommands)
	for number in range(100):
		result.error=f'Error {number}'
		app.show_equation_result(label,result,app.active_view)
	assert tuple(label._tclCommands)==commands
	assert label._equation_error=='Error 99'


def test_unchanged_preferences_do_not_restart_services(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify unchanged preferences do not restart services.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog=PreferencesDialog(app);app.update()
	calls=[]
	for name in ('refresh_spelling','setup_menu','configure_toolbar','toggle_toolbar','apply_editor_colors'):
		monkeypatch.setattr(app,name,lambda *args,operation=name,**kw:calls.append(operation))
	monkeypatch.setattr(app.kde_theme,'refresh',lambda:calls.append('theme'))
	assert dialog.apply()
	assert calls==[]
	assert not any(str(widget.cget('textvariable'))==str(app.kde_theme.status) for widget in dialog.pages['Appearance'].winfo_children() if 'textvariable' in widget.keys())
	dialog.destroy()


def test_many_edits_keep_equation_widgets_marks_and_bindings_stable(app: Application) -> None:
	"""Verify many edits keep equation widgets marks and bindings stable.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'Ordinary prose $x$ after\n'+'A line of ordinary prose.\n'*200)
	wait_for(app,lambda:all(card.populated for card in app.preview_bindings))
	# after() callbacks share Tkinter's command list with persistent bindings.
	# Compare settled states, rather than counting one pending paint as a leak.
	wait_for(app,lambda:app.editor.spelling.paint_timer is None)
	widget=app.preview_bindings[0].widget;image=widget.cget('image')
	commands=tuple(app.editor._tclCommands)
	marks=set(app.editor.mark_names());tags=set(app.editor.tag_names())
	for number in range(1000):
		app.document._group=None
		app.editor.replace('1.1','1.2','r' if number%2 else 's')
		if number%25==0:app.update()
	app.update()
	wait_for(app,lambda:app.editor.spelling.paint_timer is None)
	assert app.preview_bindings[0].widget is widget and widget.cget('image')==image
	assert tuple(app.editor._tclCommands)==commands
	assert set(app.editor.mark_names())==marks and set(app.editor.tag_names())==tags
	assert app.document.history_bytes<1024*1024
