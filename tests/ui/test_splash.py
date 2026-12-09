"""Splash transport is optional and closes on success, failure, or parent EOF."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import pytest


import io
import json
from queue import SimpleQueue
from threading import Event
from types import SimpleNamespace
import sys

from tyx.ui.splash import process as splash


def test_transport_uses_current_python_and_bounded_messages(monkeypatch: pytest.MonkeyPatch) -> None:
	closed=Event();sink=io.StringIO();calls=[]
	process=SimpleNamespace(stdin=sink,poll=lambda:None,wait=lambda **kw:closed.set())
	monkeypatch.setattr(splash.subprocess,'Popen',lambda *args,**kw:(calls.append((args,kw)) or process))
	with splash.SplashProcess() as screen:
		screen.progress(150,'Loading α.typ')
		assert json.loads(sink.getvalue())==[100,'Loading α.typ']
	assert closed.wait(2) and sink.closed
	assert calls[0][0][0][0]==sys.executable
	assert calls[0][1]['encoding']=='utf-8'
	screen.close();screen.progress(50,'ignored')


def test_unavailable_splash_does_not_block_startup(monkeypatch: pytest.MonkeyPatch) -> None:
	def fail(*args: Any,**kwargs: Any) -> None:raise OSError('Process unavailable')
	monkeypatch.setattr(splash.subprocess,'Popen',fail)
	with splash.SplashProcess() as screen:screen.progress(50,'Continue loading')
	assert screen.closed and screen.process is None


def test_parent_reads_one_placement_before_mapping_its_window(monkeypatch: pytest.MonkeyPatch) -> None:
	closed=Event();sink=io.StringIO()
	process=SimpleNamespace(stdin=sink,stdout=io.StringIO('[0,0,1920,1080]\n'),poll=lambda:None,wait=lambda **kw:closed.set())
	monkeypatch.setattr(splash.subprocess,'Popen',lambda *a,**kw:process)
	with splash.SplashProcess() as screen:
		assert screen.placement()==(0,0,1920,1080)
		screen.progress(50,'Loading')
		assert json.loads(sink.getvalue())==[50,'Loading']
	assert closed.wait(2)


def test_bad_placement_is_optional_and_old_movement_messages_are_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
	process=SimpleNamespace(stdin=io.StringIO(),stdout=io.StringIO('[true,0,500,600]\n'),poll=lambda:None,wait=lambda **kw:None)
	monkeypatch.setattr(splash.subprocess,'Popen',lambda *a,**kw:process)
	with splash.SplashProcess() as screen:assert screen.placement() is None
	from tyx.ui.splash.window import receive
	messages=SimpleQueue()
	receive(io.StringIO('["window",[-1800,80,1120,840]]\n[70,"Loading"]\n'),messages)
	assert messages.get()==(70,'Loading')
	assert messages.get() is None and messages.empty()


def test_reader_accepts_progress_ignores_bad_input_and_signals_eof() -> None:
	from tyx.ui.splash.window import receive
	messages=SimpleQueue()
	receive(io.StringIO('bad\n[40,"Loading"]\nnull\n[Infinity,"bad"]\n'),messages)
	assert messages.get()==(40,'Loading') and messages.get() is None and messages.empty()


def test_launcher_shows_and_closes_splash_before_editor_mainloop(monkeypatch: pytest.MonkeyPatch) -> None:
	from tyx.application import cli, startup
	order=[]
	class Screen:
		def __enter__(self) -> Any:order.append('splash');return self
		def progress(self,*args: Any) -> None:order.append('progress')
		def __exit__(self,*args: Any) -> None:order.append('closed')
	class Resources:
		def __enter__(self) -> Any:return self
		def __exit__(self,*args: Any) -> None:pass
	class App:
		def __init__(self,*args: Any,**kwargs: Any) -> None:assert order[0]=='splash';order.append('editor')
		def mainloop(self) -> None:assert order[-1]=='closed';order.append('mainloop')
	monkeypatch.setattr(splash,'SplashProcess',Screen)
	monkeypatch.setattr(startup,'StartupResources',Resources)
	monkeypatch.setitem(sys.modules,'tyx.ui.app',SimpleNamespace(Application=App))
	monkeypatch.setattr(sys,'argv',['tyx'])
	cli.main();assert order==['splash','progress','editor','closed','mainloop']
