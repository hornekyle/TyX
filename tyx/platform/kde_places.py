"""Read KDE's local-folder Places bookmarks without depending on Qt/KIO."""
from __future__ import annotations


import os
from pathlib import Path
from urllib.parse import unquote,urlsplit
import xml.etree.ElementTree as ET

MAX_BOOKMARK_BYTES=2*1024*1024


def local_name(tag: str) -> str:
	"""Return the local name for the kde places.

	Parameters
	----------
	tag : str
		Tag used by this operation.

	Returns
	-------
	str
		The local name for the kde places.
	"""
	return tag.rsplit('}',1)[-1]


def metadata(element: ET.Element) -> dict[str, str]:
	"""Return the metadata for the kde places.

	Parameters
	----------
	element : ET.Element
		Element used by this operation.

	Returns
	-------
	dict[str, str]
		The metadata for the kde places.
	"""
	result={}
	for info in element:
		if local_name(info.tag)=='info':
			for item in info.iter():
				if len(item)==0:result[local_name(item.tag)]=(item.text or '').strip()
	return result


def read_places(path: str | Path | None=None) -> list[tuple[str, Path]]:
	"""Return ordered (label, absolute Path) pairs; never stat bookmark targets.

	Unavailable/malformed bookmark files simply supply no additional places.
	URI conversion deliberately excludes KIO protocols and non-local file
	authorities.

	Parameters
	----------
	path : str or pathlib.Path, optional
		XBEL bookmarks file; omitted values use the standard KDE places
		location.

	Returns
	-------
	list of (str, pathlib.Path)
		Bookmark labels and local absolute paths, preserving file order.
	"""
	if path is None:
		data=Path(os.environ.get('XDG_DATA_HOME',''))
		if not data.is_absolute():data=Path.home()/'.local'/'share'
		path=data/'user-places.xbel'
	try:
		with Path(path).open('rb') as stream:source=stream.read(MAX_BOOKMARK_BYTES+1)
		if len(source)>MAX_BOOKMARK_BYTES:return []
		root=ET.fromstring(source)
	except (OSError,ValueError,LookupError,ET.ParseError):return []
	if local_name(root.tag)!='xbel':return []
	if metadata(root).get('GroupState-Places-IsHidden','').casefold() in ('true','1'):return []
	places=[];seen=set()
	for bookmark in root.iter():
		if local_name(bookmark.tag)!='bookmark':continue
		meta=metadata(bookmark)
		if meta.get('IsHidden','').casefold() in ('true','1') or meta.get('UDI'):continue
		if meta.get('OnlyInApp','') not in ('','tyx','TyX','org.tyx.TyX'):continue
		try:
			url=urlsplit(bookmark.get('href',''))
			if url.scheme.casefold()!='file' or url.netloc.casefold() not in ('','localhost') or url.query or url.fragment:continue
			value=unquote(url.path,errors='strict')
			if '\0' in value:continue
			folder=Path(value)
			if not folder.is_absolute():continue
		except (ValueError,UnicodeError):continue
		key=os.path.normcase(os.path.normpath(str(folder)))
		if key in seen:continue
		seen.add(key)
		title=next((item for item in bookmark if local_name(item.tag)=='title'),None)
		label=' '.join(''.join(title.itertext()).split()) if title is not None else ''
		places.append((label or folder.name or str(folder),folder))
	return places
