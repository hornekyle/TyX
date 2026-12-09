"""Targeted per-user MIME defaults without rewriting unrelated settings."""
from __future__ import annotations
from pathlib import Path
import os
import re


def mime_default(data: bytes, mime: str, desktop: str) -> bytes:
	"""Set one default while retaining comments, other types and fallbacks.

	Parameters
	----------
	data : bytes
		Existing mimeapps.list contents.
	mime : str
		MIME type whose default is being configured.
	desktop : str
		Installed desktop-file identifier.

	Returns
	-------
	bytes
		Updated contents, retaining the original newline convention.
	"""
	text=data.decode('utf-8',errors='surrogateescape');newline='\r\n' if '\r\n' in text else '\n'
	lines=[];section='';found=False
	for line in text.splitlines(keepends=True):
		stripped=line.strip()
		if stripped.startswith('[') and stripped.endswith(']'):
			if section=='[Default Applications]' and not found:
				if lines and not lines[-1].endswith(('\n','\r')):lines[-1]+=newline
				lines.append(f'{mime}={desktop};'+newline);found=True
			section=stripped
		key,separator,value=line.partition('=')
		if separator and key.strip()==mime:
			apps=[item.strip() for item in value.strip().split(';') if item.strip() and item.strip()!=desktop]
			if section=='[Default Applications]':
				line=f'{mime}='+ ';'.join([desktop,*apps])+';'+newline;found=True
			elif section=='[Removed Associations]':line=f'{mime}='+(';'.join(apps)+';' if apps else '')+newline
		lines.append(line)
	if not found:
		if lines and not lines[-1].endswith(('\n','\r')):lines[-1]+=newline
		if section!='[Default Applications]':lines.append('[Default Applications]'+newline)
		lines.append(f'{mime}={desktop};'+newline)
	return ''.join(lines).encode('utf-8',errors='surrogateescape')


def default_payloads(mime: str, desktop: str) -> list[tuple[Path,bytes]]:
	"""Configure the XDG user default and any overriding desktop-specific files.

	Parameters
	----------
	mime : str
		MIME type being assigned to TyX.
	desktop : str
		Installed desktop-file identifier.

	Returns
	-------
	list of tuple of pathlib.Path and bytes
		Files to publish through the installer's atomic writer.
	"""
	value=os.environ.get('XDG_CONFIG_HOME','');config=Path(value) if value and Path(value).is_absolute() else Path.home()/'.config'
	paths=[config/'mimeapps.list']
	for name in os.environ.get('XDG_CURRENT_DESKTOP','').lower().split(':'):
		if re.fullmatch('[a-z0-9_-]+',name):
			path=config/(name+'-mimeapps.list')
			if path.is_file():paths.append(path)
	result={}
	for path in paths:
		if path.is_symlink():path=path.resolve()
		data=path.read_bytes() if path.exists() else b''
		result[path]=mime_default(data,mime,desktop)
	return list(result.items())


def remove_desktop(data: bytes, desktop: str) -> bytes:
	"""Remove the desktop.

	Parameters
	----------
	data : bytes
		Input payload to inspect or transform.
	desktop : str
		Desktop used by this operation.

	Returns
	-------
	bytes
		Encoded byte content produced by the operation.
	"""
	text=data.decode('utf-8',errors='surrogateescape');lines=[]
	for line in text.splitlines(keepends=True):
		key,separator,value=line.partition('=')
		if separator and not line.lstrip().startswith(('#',';')) and desktop in [part.strip() for part in value.split(';')]:
			apps=[app for app in value.strip().split(';') if app and app!=desktop]
			if not apps:continue
			newline='\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
			line=key+'='+';'.join(apps)+';'+newline
		lines.append(line)
	return ''.join(lines).encode('utf-8',errors='surrogateescape')
