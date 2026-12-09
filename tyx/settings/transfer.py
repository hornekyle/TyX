"""Validated color JSON and selective ZIP exchange for settings categories."""
from __future__ import annotations
from pathlib import Path
import json
import os
import tempfile
import zipfile
import zlib
from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath
from tyx.settings.configuration_files import configuration_files
from tyx.settings.colors import validate_colors
from tyx.settings.schema import SettingsSnapshot
from tyx.settings.validation import validate_update
from tyx.settings.store import SettingsStore

MAX_FILE_BYTES=4*1024*1024


def read_payload(path: Path, kind: str) -> dict[str,object]:
	"""Read a bounded, versioned JSON settings exchange payload.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	kind : str
		Category identifying the source construct or requested operation.

	Returns
	-------
	dict[str, object]
		Setting values decoded from the checked exchange-file wrapper.
	"""
	with path.open('rb') as stream:raw=stream.read(MAX_FILE_BYTES+1)
	if len(raw)>MAX_FILE_BYTES:raise ValueError('Settings file exceeds 4 MiB.')
	data=json.loads(raw.decode('utf-8-sig'))
	if not isinstance(data,dict) or data.get('format')!=kind or type(data.get('version')) is not int or data.get('version')!=1:raise ValueError('Unsupported TyX settings file format or version.')
	values=data.get('values')
	if not isinstance(values,dict):raise ValueError('Settings values must be an object.')
	return values


def write_payload(path: Path, payload: dict[str,object]) -> None:
	"""Atomically write a bounded JSON settings exchange payload.

	Parameters
	----------
	path : Path
		Destination path for the generated or saved file.
	payload : dict[str, object]
		Data to write, transmit or process.
	"""
	if len(json.dumps(payload,indent=2).encode('utf-8'))+1>MAX_FILE_BYTES:raise ValueError('Settings export exceeds 4 MiB.')
	SettingsStore(path).write(payload)


def export_colors(path: Path, colors: dict[str,str]) -> None:
	"""Export a validated editor palette as a portable color-scheme file.

	Parameters
	----------
	path : Path
		Destination path for the generated or saved file.
	colors : dict[str, str]
		Editor palette mapping display roles to color values.
	"""
	write_payload(path,{'format':'TyX editor colors','version':1,'values':validate_colors(colors)})


def import_colors(path: Path) -> dict[str,str]:
	"""Read and validate colors from a portable palette file.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	dict[str, str]
		Complete validated palette, with omitted roles filled from
		defaults.
	"""
	values=read_payload(path,'TyX editor colors');colors={}
	for key,value in values.items():
		if not isinstance(value,str):raise ValueError('Color values must be text.')
		colors[key]=value
	return validate_colors(colors)


def category_names() -> tuple[str,...]:
	"""Return configuration category names in their display order.

	Returns
	-------
	tuple[str, ...]
		Category names in the order used by the configuration dialogs.
	"""
	return tuple(item.category for item in configuration_files(Path('preferences.json')))


def selected_categories(categories: Iterable[str] | None, available: Iterable[str]) -> tuple[str,...]:
	"""Validate a nonempty selection of available settings categories.

	Parameters
	----------
	categories : Iterable[str] | None
		Categories selected for export, import or display.
	available : Iterable[str]
		Available used by this operation.

	Returns
	-------
	tuple[str, ...]
		Selected category names in their original available-category order.
	"""
	available=tuple(available);selected=set(available if categories is None else categories)
	if not selected:raise ValueError('Select at least one settings category.')
	if selected-set(available):raise ValueError('Unknown or unavailable settings category.')
	return tuple(name for name in available if name in selected)


def export_settings(path: Path, snapshot: SettingsSnapshot, categories: Iterable[str] | None=None) -> None:
	"""Write selected settings categories into an atomic ZIP backup.

	Parameters
	----------
	path : Path
		Destination path for the generated or saved file.
	snapshot : SettingsSnapshot
		Captured immutable state to read, compare or restore.
	categories : Iterable[str] | None, optional
		Categories selected for export, import or display.
	"""
	selected=selected_categories(categories,category_names())
	values=validate_update(snapshot,{})
	payloads={item.path.name:(json.dumps({key:values[key] for key in item.keys if key in values},indent=2)+'\n').encode('utf-8')
		for item in configuration_files(Path('preferences.json')) if item.category in selected}
	if any(len(data)>MAX_FILE_BYTES for data in payloads.values()):raise ValueError('A settings category exceeds 4 MiB.')
	path.parent.mkdir(parents=True,exist_ok=True)
	fd,name=tempfile.mkstemp(dir=path.parent,prefix='.tyx-export-');os.close(fd)
	try:
		with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_DEFLATED) as archive:
			for filename,data in payloads.items():archive.writestr(filename,data)
		os.replace(name,path)
	finally:Path(name).unlink(missing_ok=True)


def read_settings_archive(path: Path) -> dict[str,dict[str,object]]:
	"""Read recognized configuration JSON members from a bounded ZIP.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	dict[str, dict[str, object]]
		Recognized category names mapped to their decoded setting values.
	"""
	known={item.path.name:item.category for item in configuration_files(Path('preferences.json'))};result={}
	try:
		with zipfile.ZipFile(path) as archive:
			if len(archive.infolist())>256:raise ValueError('Settings archive contains too many entries.')
			for entry in archive.infolist():
				if entry.is_dir():continue
				member=PurePosixPath(entry.filename)
				if member.is_absolute() or '..' in member.parts or '\\' in entry.filename:raise ValueError('Settings archive contains an unsafe file path.')
				category=known.get(member.name)
				if category is None:continue
				if category in result:raise ValueError('Duplicate configuration file: '+member.name)
				if entry.file_size>MAX_FILE_BYTES:raise ValueError(member.name+' exceeds 4 MiB.')
				with archive.open(entry) as stream:raw=stream.read(MAX_FILE_BYTES+1)
				if len(raw)>MAX_FILE_BYTES:raise ValueError(member.name+' exceeds 4 MiB.')
				data=json.loads(raw.decode('utf-8-sig'))
				if not isinstance(data,dict):raise ValueError(member.name+' must contain a JSON object.')
				result[category]=data
	except (zipfile.BadZipFile,RuntimeError,NotImplementedError,EOFError,zlib.error) as error:raise ValueError('Could not read TyX settings ZIP: '+str(error)) from error
	if not result:raise ValueError('This ZIP does not contain recognized TyX configuration files.')
	return {name:result[name] for name in category_names() if name in result}


def import_settings(path: Path, current: SettingsSnapshot, categories: Iterable[str] | None=None) -> SettingsSnapshot:
	"""Load selected ZIP categories into a settings snapshot.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	current : SettingsSnapshot
		Current used by this operation.
	categories : Iterable[str] | None, optional
		Categories selected for export, import or display.

	Returns
	-------
	SettingsSnapshot
		Complete typed settings snapshot containing the resulting values.
	"""
	return import_categories(read_settings_archive(path),current,categories)


def import_categories(payloads: Mapping[str,dict[str,object]], current: SettingsSnapshot, categories: Iterable[str] | None=None) -> SettingsSnapshot:
	"""Merge validated selected categories without changing saved settings.

	Parameters
	----------
	payloads : Mapping[str, dict[str, object]]
		Payloads used by this operation.
	current : SettingsSnapshot
		Current used by this operation.
	categories : Iterable[str] | None, optional
		Categories selected for export, import or display.

	Returns
	-------
	SettingsSnapshot
		Complete typed settings snapshot containing the resulting values.
	"""
	selected=selected_categories(categories,payloads)
	baseline=current.to_flat();values: dict[str,object]={}
	for item in configuration_files(Path('preferences.json')):
		if item.category not in selected:continue
		data=payloads[item.category]
		unknown=set(data)-set(item.keys)
		if unknown:raise ValueError(item.category+': unknown settings: '+', '.join(sorted(unknown)))
		values.update({key:value for key,value in data.items() if key in baseline})
	colors=values.get('editor_colors')
	if isinstance(colors,dict) and 'background' in colors and 'editor_background' not in values:
		values['editor_background']=colors['background']
	for key,default in baseline.items():
		if key not in values:continue
		value=values[key]
		if isinstance(default,bool) and not isinstance(value,bool):raise ValueError(f'{key} must be true or false.')
		if isinstance(default,str) and not isinstance(value,str):raise ValueError(f'{key} must be text.')
		if isinstance(default,dict) and not isinstance(value,dict):raise ValueError(f'{key} must be an object.')
		if isinstance(default,(tuple,list)) and (not isinstance(value,list) or not all(isinstance(item,str) for item in value)):raise ValueError(f'{key} must be a list of text values.')
	if 'toolbar_display' in values:values['mode']=values.pop('toolbar_display')
	try:return SettingsSnapshot.from_flat(validate_update(current,values))
	except (TypeError,KeyError,AttributeError) as error:raise ValueError(f'Invalid settings values: {error}') from error
