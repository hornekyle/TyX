"""Monitor selection is done once, before displaying the splash."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import pytest


from types import SimpleNamespace
import subprocess
from tyx.ui.splash import position as position


def test_monitor_selection_includes_negative_coordinates() -> None:
	"""Verify monitor selection includes negative coordinates."""
	output='Monitors: 2\n 0: +DP-1 1920/520x1080/290-1920+0 DP-1\n 1: +*eDP-1 2560/600x1440/340+0+0 eDP-1\n'
	assert position.monitor_at_pointer(output,(-500,400))==(-1920,0,1920,1080)
	assert position.monitor_at_pointer(output,(200,500))==(0,0,2560,1440)
	assert position.monitor_at_pointer(output,(3000,0)) is None


def test_missing_or_slow_monitor_discovery_uses_tk_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify missing or slow monitor discovery uses Tk fallback.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	root=SimpleNamespace(tk=SimpleNamespace(call=lambda *args:'x11'),
		winfo_vrootx=lambda:0,winfo_vrooty=lambda:0,winfo_vrootwidth=lambda:1920,winfo_vrootheight=lambda:1080)
	monkeypatch.setattr(position.shutil,'which',lambda name:None)
	assert position.startup_area(root)==(0,0,1920,1080)
	monkeypatch.setattr(position.shutil,'which',lambda name:'/usr/bin/xrandr')
	def timeout(*args: Any,**kwargs: Any) -> None:
		"""Return the timeout for the startup position.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise subprocess.TimeoutExpired(args[0],.3)
	monkeypatch.setattr(position.subprocess,'run',timeout)
	assert position.startup_area(root)==(0,0,1920,1080)
