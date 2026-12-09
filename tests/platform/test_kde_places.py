"""KDE XBEL locations: local URI decoding, visibility and graceful fallback."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import pytest


from pathlib import Path
from xml.sax.saxutils import escape
from tyx.platform.kde_places import read_places, MAX_BOOKMARK_BYTES


def bookmark(path: str | Path,label: str,metadata: str='') -> Any:
	"""Return the bookmark for the kde places.

	Parameters
	----------
	path : str | Path
		Filesystem path of the file or directory being processed.
	label : str
		Label identifying the item or reference target.
	metadata : str, optional
		Test case metadata supplied to this regression check.

	Returns
	-------
	object
		The bookmark for the kde places.
	"""
	return f'<bookmark href="{path.as_uri()}"><title>{escape(label)}</title><info><metadata owner="http://www.kde.org">{metadata}</metadata></info></bookmark>'


def test_data_home_names_order_hidden_and_local_uri_decoding(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify data home names order hidden and local uri decoding.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setenv('XDG_DATA_HOME',str(tmp_path));folder=tmp_path/'Research & Δ notes'
	entries=[bookmark(folder,'My research & notes'),bookmark(tmp_path/'Other','Second'),bookmark(folder,'Duplicate'),bookmark(tmp_path/'Hidden','Hidden','<IsHidden>true</IsHidden>'),bookmark(tmp_path/'Private','Private','<OnlyInApp>dolphin</OnlyInApp>'),bookmark(tmp_path/'Ours','Only ours','<OnlyInApp>tyx</OnlyInApp>')]
	path=tmp_path/'user-places.xbel';source='<!DOCTYPE xbel><xbel>'+''.join(entries)+'</xbel>';path.write_text(source)
	assert read_places()==[('My research & notes',folder),('Second',tmp_path/'Other'),('Only ours',tmp_path/'Ours')]
	assert path.read_text()==source


def test_unsupported_urls_devices_and_namespaced_xbel(tmp_path: Path) -> None:
	"""Verify unsupported URLs devices and namespaced xbel.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'places.xbel';folder=tmp_path/'a b'
	path.write_text('<xbel xmlns="urn:test">'+bookmark(folder,'Local')+'<bookmark href="sftp://host/tmp"><title>Remote</title></bookmark><bookmark href="trash:/"><title>Trash</title></bookmark><bookmark href="file://otherhost/tmp"><title>Other host</title></bookmark><bookmark href="file:relative"><title>Relative</title></bookmark><bookmark href="file:///bad%00name"><title>NUL</title></bookmark><bookmark href="file:///invalid%ff"><title>Encoding</title></bookmark>'+bookmark(tmp_path/'disk','Device','<UDI>disk-id</UDI>')+'</xbel>')
	assert read_places(path)==[('Local',folder)]
	path.write_text('<xbel><info><metadata><GroupState-Places-IsHidden>true</GroupState-Places-IsHidden></metadata></info>'+bookmark(folder,'Hidden group')+'</xbel>')
	assert read_places(path)==[]


def test_fallback_missing_malformed_and_bounded_input(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify fallback missing malformed and bounded input.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	assert read_places(tmp_path/'missing')==[]
	path=tmp_path/'places'
	for source in ('<xbel>broken','<not-xbel/>','<?xml version="1.0" encoding="nosuch"?><xbel/>','x'*(MAX_BOOKMARK_BYTES+1)):
		path.write_text(source);assert read_places(path)==[]
	monkeypatch.setenv('HOME',str(tmp_path));monkeypatch.setenv('XDG_DATA_HOME','relative-is-not-valid')
	data=tmp_path/'.local'/'share';data.mkdir(parents=True)
	(data/'user-places.xbel').write_text('<xbel>'+bookmark(tmp_path/'Local','Fallback')+'</xbel>')
	assert read_places()==[('Fallback',tmp_path/'Local')]


def test_loading_never_stats_favorite_targets(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify loading never stats favorite targets.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'places';folder=tmp_path/'offline-mount'
	path.write_text('<xbel>'+bookmark(folder,'Offline')+'</xbel>')
	def forbidden(*args: Any) -> None:
		"""Return the forbidden for the kde places.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		"""
		raise AssertionError('Bookmark target was probed')
	monkeypatch.setattr(Path,'is_dir',forbidden)
	monkeypatch.setattr(Path,'resolve',forbidden)
	assert read_places(path)==[('Offline',folder)]
