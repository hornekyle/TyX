"""One initial projection and bounded, refreshable font discovery."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	import pytest
	import tkinter as tk


import threading
from tests.ui.test_gui import app,pytestmark
from tyx.ui.app import Application
from tyx.ui.editor.text import WritingText
from tyx.ui.editor.fonts import available_families, resolve_family


def test_initial_blank_editor_projects_once_and_can_type(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'))
	calls=[];project=WritingText.project
	def record(widget: tk.Widget,*args: Any,**kwargs: Any) -> Any:calls.append(widget);return project(widget,*args,**kwargs)
	monkeypatch.setattr(WritingText,'project',record)
	root=Application()
	try:
		root.update()
		assert calls==[root.editor] and root.editor.projection_ready
		assert root.renderer.pool is None
		root.editor.insert('1.0','Ready to write');assert root.document.text=='Ready to write'
	finally:root.destroy()


def test_font_family_discovery_reuses_one_interpreter_cache(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	from tkinter import font
	calls=[];families=font.families
	def enumerate_fonts(root: tk.Misc) -> Any:calls.append(threading.get_ident());return families(root)
	monkeypatch.setattr(font,'families',enumerate_fonts)
	available_families(app,refresh=True)
	for _ in range(4):
		for generic in ('sans','serif','mono'):resolve_family(app,generic)
		app.active_tab.refresh_fonts()
	assert calls==[threading.get_ident()]


def test_failed_command_line_open_leaves_a_ready_blank_editor(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	from tyx.ui import app as module
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'))
	errors=[];monkeypatch.setattr(module.messagebox,'showerror',lambda *args,**kw:errors.append(args))
	root=Application(tmp_path/'missing.typ')
	try:
		assert errors and root.editor.projection_ready and root.document.text==''
		root.editor.insert('1.0','Still ready');assert root.document.text=='Still ready'
	finally:root.destroy()
