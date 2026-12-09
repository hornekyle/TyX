"""Qt-free discovery of desktop colors and font preferences."""
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
	import pathlib
from pathlib import Path
import configparser
import os
from tyx.settings.theme_types import PaletteSnapshot

DEFAULTS=dict(window='#eff0f1',text='#232629',view='#ffffff',view_text='#232629',alternate='#f7f7f7',button='#eff0f1',button_text='#232629',highlight='#3daee9',highlight_text='#ffffff',disabled='#7f8c8d',tooltip='#f7f7f7',tooltip_text='#232629',border='#a0a3a5',link='#2980b9')

COLOR_KEYS={'window':('Window','BackgroundNormal'),'text':('Window','ForegroundNormal'),'view':('View','BackgroundNormal'),'view_text':('View','ForegroundNormal'),'alternate':('View','BackgroundAlternate'),'button':('Button','BackgroundNormal'),'button_text':('Button','ForegroundNormal'),'highlight':('Selection','BackgroundNormal'),'highlight_text':('Selection','ForegroundNormal'),'disabled':('Window','ForegroundInactive'),'tooltip':('Tooltip','BackgroundNormal'),'tooltip_text':('Tooltip','ForegroundNormal'),'border':('Window','DecorationFocus'),'link':('View','ForegroundLink')}

def locations() -> tuple[list[pathlib.Path], list[pathlib.Path]]:
	"""Return the locations for the desktop settings.

	Returns
	-------
	tuple[list[pathlib.Path], list[pathlib.Path]]
		The locations for the desktop settings.
	"""
	config=[Path(p) for p in os.environ.get('XDG_CONFIG_DIRS','/etc/xdg').split(os.pathsep) if p]
	config.insert(0,Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config')))
	data=[Path(p) for p in os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(os.pathsep) if p]
	data.insert(0,Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share')))
	return config,data

def parser(paths: list[pathlib.Path]) -> configparser.ConfigParser:
	"""Return the parser for the desktop settings.

	Parameters
	----------
	paths : list[pathlib.Path]
		Resolved file locations used by the operation.

	Returns
	-------
	configparser.ConfigParser
		The parser for the desktop settings.
	"""
	result=configparser.ConfigParser(interpolation=None,strict=False,delimiters=('=',))
	result.optionxform=str
	for path in reversed(paths):
		try:
			with path.open(encoding='utf-8') as stream:result.read_file(stream)
		except (OSError,UnicodeError,configparser.Error):continue
	return result

def color(value: str,default: str) -> str:
	"""Color the desktop settings.

	Parameters
	----------
	value : str
		Value to validate, assign or convert.
	default : str
		Fallback or initial value when no explicit choice is available.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	try:
		if value.startswith('#') and len(value)==7:int(value[1:],16);return value.lower()
		parts=[int(v.strip()) for v in value.split(',')]
		if len(parts) not in (3,4) or any(not 0<=v<=255 for v in parts):return default
		return '#'+''.join(f'{v:02x}' for v in parts[:3])
	except (AttributeError,TypeError,ValueError):return default

def palette_snapshot() -> PaletteSnapshot:
	"""Return the palette snapshot for the desktop settings.

	Returns
	-------
	PaletteSnapshot
		The palette snapshot for the desktop settings.
	"""
	configs,data=locations();paths=[p/'kdeglobals' for p in configs]
	settings=parser(paths);scheme=settings.get('General','ColorScheme',fallback='')
	base=configparser.ConfigParser(interpolation=None);base.optionxform=str
	if scheme and Path(scheme).name==scheme:
		base=parser([p/'color-schemes'/f'{scheme}.colors' for p in data])
	colors={}
	for key,(group,entry) in COLOR_KEYS.items():
		value=settings.get('Colors:'+group,entry,fallback=base.get('Colors:'+group,entry,fallback=''))
		colors[key]=color(value,DEFAULTS[key])
	font_values=settings.get('General','font',fallback='').split(',')
	font: tuple[str, int] | None
	try: font=(font_values[0],max(6,min(30,round(float(font_values[1])))))
	except (IndexError,ValueError,OverflowError):font=None
	files=set(paths)
	stamps=[]
	for path in sorted(files):
		try:
			stat=path.stat();stamps.append((str(path),stat.st_mtime_ns,stat.st_size))
		except OSError:continue
	return dict(colors=colors,font=font,scheme=scheme or 'current Plasma colors',fingerprint=(tuple(stamps),tuple(sorted(colors.items())),font,scheme),found=any(p.is_file() for p in paths))

