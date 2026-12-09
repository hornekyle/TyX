"""Per-platform application identities and configuration namespaces."""
from __future__ import annotations
from typing import Any


from pathlib import Path
import pytest

from tyx.settings import preferences
from tyx.platform.native_window import APP_ID, WM_CLASS
from tyx.platform.windows_installation import PROG_ID, CAPABILITIES


@pytest.mark.parametrize('platform,relative', [
	('linux', 'config/tyx/preferences.json'),
	('win32', 'roaming/TyX/preferences.json'),
	('darwin', 'Library/Application Support/TyX/preferences.json'),
])
def test_settings_namespace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: Any, relative: Any) -> None:
	"""Verify settings namespace.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	platform : object
		Test case platform supplied to this regression check.
	relative : object
		Test case relative supplied to this regression check.
	"""
	monkeypatch.delenv('TYX_CONFIG_DIR', raising=False)
	monkeypatch.setattr(preferences.sys, 'platform', platform)
	monkeypatch.setattr(Path, 'home', lambda: tmp_path)
	monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
	monkeypatch.setenv('APPDATA', str(tmp_path / 'roaming'))
	assert preferences.Preferences().path == tmp_path / relative


def test_desktop_and_windows_identities() -> None:
	"""Verify desktop and windows identities."""
	assert APP_ID == 'org.tyx.TyX'
	assert WM_CLASS == b'tyx\0TyX\0'
	assert PROG_ID == 'TyX.Document'
	assert CAPABILITIES == r'Software\TyX\Capabilities'
