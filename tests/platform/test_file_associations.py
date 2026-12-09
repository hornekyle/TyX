"""Project MIME defaults preserve unrelated file-manager preferences."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.platform.file_associations import mime_default, default_payloads
from tyx.platform.installation import PROJECT_MIME


@pytest.mark.parametrize('newline',['\n','\r\n'])
def test_project_default_preserves_other_types_comments_and_fallbacks(newline: str) -> None:
	"""Verify project default preserves other types comments and fallbacks.

	Parameters
	----------
	newline : str
		Test case newline supplied to this regression check.
	"""
	text=newline.join(('# Keep this comment','[Default Applications]','text/vnd.typst=old-editor.desktop;',PROJECT_MIME+'=old-project.desktop;','[Removed Associations]',PROJECT_MIME+'=org.tyx.TyX.desktop;unwanted.desktop;','image/png=viewer.desktop;',''))
	updated=mime_default(text.encode(),PROJECT_MIME,'org.tyx.TyX.desktop').decode()
	assert '# Keep this comment'+newline in updated and 'text/vnd.typst=old-editor.desktop;'+newline in updated
	assert PROJECT_MIME+'=org.tyx.TyX.desktop;old-project.desktop;'+newline in updated
	assert PROJECT_MIME+'=unwanted.desktop;'+newline in updated and 'image/png=viewer.desktop;'+newline in updated
	assert mime_default(updated.encode(),PROJECT_MIME,'org.tyx.TyX.desktop')==updated.encode()


@pytest.mark.parametrize('text',['','[Added Associations]\ntext/plain=editor.desktop;','[Default Applications]\nimage/png=viewer.desktop;\n[Added Associations]\n','[Default Applications]'])
def test_missing_project_default_is_inserted_in_the_default_group(text: str) -> None:
	"""Verify missing project default is inserted in the default group.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.
	"""
	import configparser
	updated=mime_default(text.encode(),PROJECT_MIME,'org.tyx.TyX.desktop')
	parser=configparser.ConfigParser(interpolation=None);parser.read_string(updated.decode())
	assert parser['Default Applications'][PROJECT_MIME]=='org.tyx.TyX.desktop;'


def test_desktop_override_and_symlink_are_updated_without_changing_other_defaults(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify desktop override and symlink are updated preserving other defaults.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setenv('XDG_CONFIG_HOME',str(tmp_path));monkeypatch.setenv('XDG_CURRENT_DESKTOP','KDE:../unsafe')
	actual=tmp_path/'linked-settings';actual.write_text('[Default Applications]\ntext/plain=editor.desktop;\n')
	(tmp_path/'mimeapps.list').symlink_to(actual)
	kde=tmp_path/'kde-mimeapps.list';kde.write_text('[Default Applications]\n'+PROJECT_MIME+'=previous.desktop;\n')
	payloads=dict(default_payloads(PROJECT_MIME,'org.tyx.TyX.desktop'))
	assert set(payloads)=={actual,kde} and (tmp_path/'mimeapps.list').is_symlink()
	assert b'text/plain=editor.desktop;' in payloads[actual]
	assert (PROJECT_MIME+'=org.tyx.TyX.desktop;previous.desktop;').encode() in payloads[kde]
	assert b'org.tyx' not in actual.read_bytes()
