"""Verify explicit controller registration and split-view ownership."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from tyx.ui.preview.binding import PreviewBinding
from tyx.ui.preview.controller import PreviewController
from tests.ui.test_gui import app, pytestmark
from tyx.ui.app import Application


def test_preview_queue_uses_registrations_without_editor_internals() -> None:
	"""Verify preview queue uses registrations without editor internals."""
	request = SimpleNamespace(key='pending')
	binding = PreviewBinding(SimpleNamespace(), request=request)
	source = SimpleNamespace(preview_bindings=[binding], draft=None)
	captured = []
	renderer = SimpleNamespace(request=lambda values: captured.extend(values))
	application = SimpleNamespace(render_sessions=lambda: [source])
	controller = PreviewController(application, renderer)
	controller.queue_rendering()
	assert captured == [request]
	binding.populated = True; captured.clear(); controller.queue_rendering()
	assert captured == []


def test_split_views_share_model_and_own_editing_controllers(app: Application) -> None:
	"""Verify split views share model and own editing controllers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	first = app.active_view
	app.workspace.split('horizontal'); app.update()
	second = app.active_view
	assert first.session is second.session
	assert first.editing is not second.editing
	assert first.editing.context is first and second.editing.context is second
	assert first.session in app.workspace_controller.model.documents


def test_component_facade_preserves_class_identity() -> None:
	"""Verify component facade preserves class identity."""
	import tyx.components as legacy
	from tyx.ui.components import widgets, equation, blocks, arguments, fragments
	assert legacy is widgets
	assert widgets.InlineEquation is equation.InlineEquation
	assert widgets.InlineBlock is blocks.InlineBlock
	assert widgets.InlineFigure is blocks.InlineFigure
	assert widgets.InlineCommand is blocks.InlineCommand
	assert widgets.ArgumentField is arguments.ArgumentField
	assert widgets.FragmentSession is fragments.FragmentSession


def test_preview_owner_requires_only_zoom(app: Application) -> None:
	"""Verify preview owner requires only zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from io import BytesIO
	from PIL import Image
	from tyx.services.rendering import Result, Request
	from tkinter import ttk
	data=BytesIO();Image.new('RGBA',(4,4),'red').save(data,format='PNG')
	request=Request('$x$');result=Result(request.key,data.getvalue())
	view=SimpleNamespace(zoom=100)
	first=ttk.Label(app);second=ttk.Label(app)
	app.renderer.remember(result)
	app.previews.show_equation_result(first,result,view)
	binding=PreviewBinding(first,request.key,True,request)
	assert app.previews.adopt_equation_preview(second,request,view,[binding]) is result
	assert first._equation_photo is second._equation_photo
	app.previews.clear_equation_preview(second,'No equation')
	assert second._equation_photo is None
	first.destroy();second.destroy()


def test_argument_editor_cancels_its_own_highlight_callback(app: Application) -> None:
	"""Verify argument editor cancels its own highlight callback.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tests.ui.test_gui import set_document
	app.set_inline_commands(['note']);set_document(app,'#note(title:"Title")[Body]')
	app.open_component(app.document.index.components[0]);block=app.draft
	block.arguments_text.insert('end-1c',', value: 1');block.arguments_modified()
	timer=block.arguments_highlight_timer
	assert timer is not None
	app.cancel_equation()
	assert timer not in app.tk.splitlist(app.tk.call('after','info'))
