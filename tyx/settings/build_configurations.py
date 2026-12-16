"""Named build configurations and legacy flat-setting compatibility."""
from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from tyx.settings.rendering import validate_render_threads

BUILD_DEFAULTS: dict[str,object] = dict(build_command='',build_directory='.',preview_root='.',render_figures=True,render_inline_commands=True,render_threads=4,build_method='shell',archive_typst_arguments='')


def validate_configuration(values: Mapping[str,object]) -> dict[str,object]:
	"""Validate all settings captured by a named build configuration.

	Parameters
	----------
	values : mapping of str to object
		Command, directories, rendering settings and build method.

	Returns
	-------
	dict of str to object
		Independent validated configuration.
	"""
	result={key:values.get(key,default) for key,default in BUILD_DEFAULTS.items()}
	if not all(isinstance(result[key],str) for key in ('build_command','build_directory','preview_root','archive_typst_arguments')):raise ValueError('Build commands, arguments and directories must be text.')
	if any(not isinstance(result[key],bool) for key in ('render_figures','render_inline_commands')):raise ValueError('Rendering options must be enabled or disabled.')
	result['render_threads']=validate_render_threads(result['render_threads'])
	if result['build_method'] not in ('shell','typst'):raise ValueError('Choose Shell command or python-typst for the build method.')
	return result


def validate_configurations(values: object) -> dict[str,dict[str,object]]:
	"""Validate uniquely named configurations, including an empty initial list.

	Parameters
	----------
	values : object
		Configuration dictionary supplied by storage or preferences.

	Returns
	-------
	dict of str to dict
		Validated configurations in their original order.
	"""
	if not isinstance(values,dict):raise ValueError('Build configurations must be a mapping.')
	result: dict[str,dict[str,object]]={};seen=set()
	for name,settings in values.items():
		if not isinstance(name,str) or not name.strip() or name!=name.strip() or len(name)>80 or any(ord(char)<32 for char in name):raise ValueError('Configuration names must contain 1–80 visible characters without outer whitespace.')
		if name.casefold() in seen:raise ValueError('Build configuration names must be unique.')
		if not isinstance(settings,dict):raise ValueError('Each build configuration must contain its settings.')
		seen.add(name.casefold());result[name]=validate_configuration(settings)
	return result


def load_configurations(values: Mapping[str,object]) -> tuple[dict[str,dict[str,object]],str]:
	"""Decode named settings or migrate the existing build settings as Default.

	Parameters
	----------
	values : mapping of str to object
		Saved preferences after ordinary field migration.

	Returns
	-------
	tuple of dict and str
		Validated profiles and selected name.
	"""
	try:profiles=validate_configurations(values.get('build_configurations'))
	except ValueError:
		fallback=dict(values)
		if fallback.get('build_method','shell') not in ('shell','typst'):fallback['build_method']='shell'
		profiles={'Default':validate_configuration(fallback)}
	if not profiles:return {},''
	active=values.get('active_build_configuration')
	return profiles,active if isinstance(active,str) and active in profiles else next(iter(profiles))


def configuration_update(current: Mapping[str,object], overrides: Mapping[str,object], flat: Mapping[str,object]) -> dict[str,object]:
	"""Keep selected settings and compatibility fields synchronized on writes.

	Parameters
	----------
	current : mapping of str to object
		Current complete preferences.
	overrides : mapping of str to object
		Requested preference changes.
	flat : mapping of str to object
		Ordinary validated build fields for compatibility callers.

	Returns
	-------
	dict of str to object
		Profiles, selection and selected flat build settings.
	"""
	previous,old_active=load_configurations(current)
	requested=overrides.get('build_configurations')
	profiles=validate_configurations(requested) if requested is not None else previous
	active=overrides.get('active_build_configuration')
	if active is None:active=old_active if old_active in profiles else next(iter(profiles),'')
	if not profiles:
		if active!='':raise ValueError('No build configuration is available to select.')
		values={key:flat.get(key,current.get(key,default)) for key,default in BUILD_DEFAULTS.items()}
		return {**validate_configuration(values),'build_configurations':{},'active_build_configuration':''}
	if not isinstance(active,str) or active not in profiles:raise ValueError('Choose an existing build configuration.')
	if profiles==previous and active==old_active:
		values={key:flat.get(key,current.get(key,default)) for key,default in BUILD_DEFAULTS.items()}
		profiles[active]=validate_configuration(values)
	return {**profiles[active],'build_configurations':profiles,'active_build_configuration':cast(str,active)}
