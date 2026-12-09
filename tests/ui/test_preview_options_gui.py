"""Verify disabled body PNGs restore editable source projections.

Disabling body PNGs restores editable-on-click projections without stale
work.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import pytest
from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tests.ui.test_figure_geometry_gui import png
from tyx.settings.preferences import Preferences
from tyx.services.rendering import Result


def loaded(app: Application) -> None:
	"""Return the loaded for the preview options GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	wait_for(app,lambda:all(card.populated for session in app.render_sessions() for card in session.preview_bindings))


@pytest.mark.parametrize('figures,commands',[(True,True),(False,True),(True,False),(False,False)])
def test_independent_options_on_document_load(app: Application,figures: Any,commands: Any) -> None:
	"""Verify independent options on document load.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	figures : object
		Test case figures supplied to this regression check.
	commands : object
		Test case commands supplied to this regression check.
	"""
	app.preferences.save(render_figures=figures,render_inline_commands=commands)
	app.set_inline_commands(['note'])
	set_document(app,'#figure(caption:[Caption])[Figure $x$]\n#note(title:"Note")[Command $y$]\n$z$')
	loaded(app)
	for block,enabled in ((app.editor.figure_widgets[0],figures),(app.editor.command_widgets[0],commands)):
		assert block.lower.enabled is enabled and block.lower.has_image is enabled
		assert bool(block.lower.source_frame.winfo_manager()) is not enabled
		assert not block.lower.error_label.winfo_manager()
		assert (block.render_request is not None) is enabled
		if not enabled:
			assert [block.preview_binding.key, block.preview_binding.populated] == [None,True]
			assert block.lower.editor.equation_widgets[0].preview_binding.widget.cget('image')
	assert app.editor.equation_widgets[0].preview_binding.widget.cget('image')
	assert not app.document.dirty


def test_preferences_apply_restore_each_kind_without_touching_equations(app: Application) -> None:
	"""Verify preferences apply restore each kind without touching equations.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.set_inline_commands(['note'])
	source='#figure(caption:[Caption])[Figure]\n#note(title:"Note")[Command]\n$x$'
	set_document(app,source);loaded(app)
	figure=app.editor.figure_widgets[0];command=app.editor.command_widgets[0]
	equation=app.editor.equation_widgets[0];equation_image=equation.preview_binding.widget.cget('image')
	command_image=command.lower.picture.cget('image')
	dialog=app.show_preferences('Build')
	assert dialog.render_figures.get() and dialog.render_inline_commands.get()
	dialog.render_figures.set(False);assert dialog.apply()
	loaded(app)
	assert app.editor.figure_widgets[0] is figure and not figure.lower.has_image
	assert command.lower.picture.cget('image')==command_image
	assert not Preferences(app.preferences.path).render_figures
	dialog.render_figures.set(True);dialog.render_inline_commands.set(False);assert dialog.apply(True)
	loaded(app)
	assert figure.lower.has_image and not command.lower.has_image
	assert app.editor.equation_widgets[0] is equation and equation.preview_binding.widget.cget('image')==equation_image
	assert Preferences(app.preferences.path).render_figures and not Preferences(app.preferences.path).render_inline_commands
	command.lower.editor.edit_at_cursor();app.update()
	assert app.draft.body.document.text=='Command'
	app.draft.cancel()
	assert app.document.text==source and not app.document.dirty


def test_disable_cancels_pending_timer_and_ignores_late_result(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify disable cancels pending timer and ignores late result.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	requests=[]
	monkeypatch.setattr(app.renderer,'request',lambda values:requests.append(list(values)))
	set_document(app,'#figure(caption:[])[Body]')
	block=app.editor.figure_widgets[0];key=block.preview_binding.key
	assert block.lower.timer is not None
	dialog=app.show_preferences('Build');dialog.render_figures.set(False);assert dialog.apply(True)
	assert block.lower.timer is None and [block.preview_binding.key, block.preview_binding.populated]==[None,True]
	assert requests[-1]==[]
	block.lower.show_result(Result(key,png=png(200)))
	block.lower.show_result(Result(key,error='Late failure'))
	app.update()
	assert not block.lower.has_image and not block.lower.failed
	assert not block.lower.error_label.winfo_manager()


def test_hidden_nested_previews_follow_preferences_before_becoming_visible(app: Application) -> None:
	"""Verify hidden nested previews follow preferences before becoming visible.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note'])
	set_document(app,'#note[#figure(caption:[Inner])[Nested]]')
	parent=app.editor.command_widgets[0];loaded(app)
	assert parent.lower.has_image
	child=parent.lower.editor.figure_widgets[0]
	dialog=app.show_preferences('Build')
	dialog.render_figures.set(False);assert dialog.apply()
	assert not child.lower.enabled and [child.preview_binding.key, child.preview_binding.populated]==[None,True]
	dialog.render_inline_commands.set(False);assert dialog.apply()
	loaded(app)
	assert parent.lower.source_frame.winfo_manager() and not child.lower.has_image
	dialog.render_figures.set(True);assert dialog.apply(True)
	loaded(app)
	assert child.lower.has_image and not parent.lower.has_image
