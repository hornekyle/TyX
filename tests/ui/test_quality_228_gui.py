"""Verify bounded preview, layout and stale-menu work.

Preview bursts, repeated layout and stale menu callbacks stay
inexpensive/safe.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.components import body_preview as block_preview
from tyx.ui.menus import Menu


def test_preview_timer_burst_scans_render_queue_once(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	set_document(app,'\n'.join('#figure(caption:[])[Body]' for _ in range(30)))
	calls=[]
	monkeypatch.setattr(app,'queue_rendering',lambda:calls.append(1))
	for block in app.editor.figure_widgets:
		preview=block.lower
		if preview.timer is not None:preview.container.after_cancel(preview.timer)
		preview.enqueue()
	assert calls==[]
	app.update();assert calls==[1]
	for _ in range(30):app.schedule_rendering()
	app.queue_rendering=type(app).queue_rendering.__get__(app)
	app.queue_rendering()
	assert app.render_queue_timer is None


def test_unchanged_preview_layout_avoids_path_resolution_and_request_hashing(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	set_document(app,'#figure(caption:[])[Body]')
	preview=app.editor.figure_widgets[0].lower
	request=preview.render_request
	def unexpected(*args: Any,**kwargs: Any) -> None:raise AssertionError('Rebuilt an unchanged preview')
	monkeypatch.setattr(block_preview,'Request',unexpected)
	monkeypatch.setattr(block_preview,'working_directory',unexpected)
	for _ in range(30):preview.refresh();preview.set_width(preview.owner.preview_width)
	assert preview.render_request is request
	preview.release();preview.release()
	assert preview.render_request is None and preview.request_inputs is None and preview.body==''


def test_edge_hover_reuses_metrics_and_unchanged_paints(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	from tkinter import font
	app.deiconify();app.update()
	button=app.dock_host.edge_buttons['references']
	def unexpected(*args: Any,**kwargs: Any) -> None:raise AssertionError('Recreated hover font')
	monkeypatch.setattr(font,'Font',unexpected)
	for _ in range(30):button.highlight(True);button.highlight(False);button.draw()


def test_delayed_cascade_survives_menu_closure_or_stale_index(app: Application) -> None:
	app.deiconify();app.update()
	menu=Menu(app);child=Menu(menu);child.add_command(label='Child')
	menu.add_cascade(label='Nested',menu=child)
	menu.tk_popup(100,100);app.update()
	controller=menu.controller;surface=menu.surface;surface.activate(0)
	surface.active=999
	controller.cascade(surface,999)
	surface.activate(0)
	child.postcommand=controller.close
	controller.cascade(surface,0)
	assert not controller.is_open
	menu.destroy()


def test_cascade_postcommand_destroying_submenu_does_not_use_deleted_widgets(app: Application) -> None:
	app.deiconify();app.update()
	menu=Menu(app);child=Menu(menu);child.add_command(label='Child')
	menu.add_cascade(label='Nested',menu=child)
	menu.tk_popup(100,100);app.update()
	controller=menu.controller;surface=menu.surface;surface.activate(0)
	child.postcommand=child.destroy
	controller.cascade(surface,0)
	assert not any(window.visible for window in controller.windows[1:])
	menu.destroy()
