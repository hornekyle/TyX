"""Read-only maintenance plans and targeted per-user uninstallation."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import sys
from tyx.platform.installation import InstallPaths, install_paths, resolve_python, check_python, refresh_desktop, PROJECT_MIME
from tyx.platform.dependencies import PythonReport
from tyx.settings.configuration_files import configuration_files
from tyx.platform.file_associations import default_payloads, remove_desktop


@dataclass(frozen=True)
class WorkItem:
	kind: str
	target: str
	action: str
	detail: str=''


@dataclass(frozen=True)
class MaintenancePlan:
	operation: str
	paths: InstallPaths
	python: Path
	report: PythonReport | None
	work: tuple[WorkItem,...]
	baselines: tuple[tuple[Path,tuple[object,...] | None],...]
	associations: tuple[Path,...]=()
	settings: Path | None=None
	registry: tuple[tuple[str,str,object],...]=()
	refresh: bool=False


@dataclass(frozen=True)
class UninstallResult:
	removed: tuple[Path,...]
	notices: tuple[str,...]=()


def signature(path: Path) -> tuple[object,...] | None:
	"""Return the signature for the maintenance.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	tuple[object, ...] | None
		The signature for the maintenance.
	"""
	try:
		stat=path.lstat()
		return stat.st_mtime_ns,stat.st_ctime_ns,stat.st_size,stat.st_ino,stat.st_mode,os.readlink(path) if path.is_symlink() else ''
	except FileNotFoundError:return None


def review_install(python_executable: str='', *, paths: InstallPaths | None=None) -> MaintenancePlan:
	"""Review the install.

	Parameters
	----------
	python_executable : str, optional
		Python executable selected for launching the application.
	paths : InstallPaths | None, optional
		Resolved file locations used by the operation.

	Returns
	-------
	MaintenancePlan
		Value produced by the requested operation.
	"""
	paths=paths or install_paths();python=resolve_python(python_executable);report=check_python(python)
	files=[paths.archive,paths.desktop,paths.icon]+([paths.mime] if paths.mime else [])
	associations=() if paths.platform=='win32' else tuple(path for path,_ in default_payloads(PROJECT_MIME,paths.desktop.name))
	files.extend(associations)
	work=[WorkItem('File',str(path),'Replace' if path.exists() or path.is_symlink() else 'Create','File association entries only; other applications are preserved.' if path in associations else '') for path in files]
	if paths.platform=='win32':
		from tyx.platform.windows_installation import registration_work
		work.extend(WorkItem('Registry',target,action,detail) for target,action,detail in registration_work(paths,python))
		work.append(WorkItem('Desktop indexes','Windows shell','Refresh'))
	else:work.append(WorkItem('Desktop indexes','MIME and application databases','Refresh','Shared desktop indexes; Python packages are unchanged.'))
	return MaintenancePlan('install',paths,python,report,tuple(work),tuple((path,signature(path)) for path in files),associations)


def review_uninstall(*, paths: InstallPaths | None=None, settings: Path | None=None) -> MaintenancePlan:
	"""Review the uninstall.

	Parameters
	----------
	paths : InstallPaths | None, optional
		Resolved file locations used by the operation.
	settings : Path | None, optional
		Configuration values controlling the operation.

	Returns
	-------
	MaintenancePlan
		Value produced by the requested operation.
	"""
	paths=paths or install_paths();files=[paths.archive,paths.desktop,paths.icon]+([paths.mime] if paths.mime else [])
	integration_changes=any(path.exists() or path.is_symlink() for path in files)
	if settings is not None:files.extend(item.path for item in configuration_files(settings))
	associations=() if paths.platform=='win32' else tuple(path for path,_ in default_payloads(PROJECT_MIME,paths.desktop.name) if path.exists())
	work=[WorkItem('File',str(path),'Remove' if path.exists() or path.is_symlink() else 'Not present') for path in files]
	for path in associations:
		data=path.read_bytes();changed=remove_desktop(data,paths.desktop.name)!=data
		integration_changes|=changed
		work.append(WorkItem('Shared associations',str(path),'Update' if changed else 'Unchanged','Remove only TyX entries; preserve other defaults and comments.'))
	registry=()
	if paths.platform=='win32':
		from tyx.platform.windows_installation import removal_registry
		registry=tuple(removal_registry())
		work.extend(WorkItem('Registry','HKCU\\'+key+' → '+(name or '(Default)'),'Remove','Only TyX-owned registration values.') for key,name,_ in registry)
	refresh=integration_changes or bool(registry)
	if refresh:work.append(WorkItem('Desktop indexes','Windows shell' if paths.platform=='win32' else 'MIME and application databases','Refresh'))
	work.append(WorkItem('Python packages','All installed packages','Keep','No package installation or removal is performed.'))
	return MaintenancePlan('uninstall',paths,Path(sys.executable),None,tuple(work),tuple((path,signature(path)) for path in (*files,*associations)),associations,settings,registry,refresh)


def validate_plan(plan: MaintenancePlan) -> None:
	"""Validate plan before they are applied.

	Parameters
	----------
	plan : MaintenancePlan
		Reviewed work plan describing the authorized file changes.
	"""
	for path,before in plan.baselines:
		if signature(path)!=before:raise OSError(f'{path} changed after the review. Rescan before continuing.')


def uninstall_application(plan: MaintenancePlan) -> UninstallResult:
	"""Uninstall the application.

	Parameters
	----------
	plan : MaintenancePlan
		Reviewed work plan describing the authorized file changes.

	Returns
	-------
	UninstallResult
		Value produced by the requested operation.
	"""
	if plan.operation!='uninstall':raise ValueError('Expected an uninstall plan.')
	validate_plan(plan);removed=[];notices=[]
	files=[plan.paths.archive,plan.paths.desktop,plan.paths.icon]+([plan.paths.mime] if plan.paths.mime else [])
	if plan.settings is not None:files.extend(item.path for item in configuration_files(plan.settings))
	# Modify shared association files before removing the application-specific files.
	from tyx.platform.installation import write_installation
	payloads=[]
	for path in plan.associations:
		data=path.read_bytes();updated=remove_desktop(data,plan.paths.desktop.name)
		if updated!=data:payloads.append((path,updated))
	if payloads:write_installation(payloads)
	if plan.paths.platform=='win32':
		from tyx.platform.windows_installation import unregister_application
		notices.extend(unregister_application(plan.registry))
	for path in files:
		try:
			if path.exists() or path.is_symlink():path.unlink();removed.append(path)
		except OSError as error:notices.append(f'Could not remove {path}: {error}')
	# Empty TyX folders may be removed; shared parent trees are never traversed.
	folders={plan.paths.archive.parent}
	if plan.settings is not None and plan.settings.parent.name.casefold()=='tyx':folders.add(plan.settings.parent)
	for folder in folders:
		try:folder.rmdir()
		except OSError:pass
	if plan.refresh and plan.paths.platform!='win32':notices.extend(refresh_desktop(plan.paths))
	elif plan.refresh:
		from tyx.platform.windows_installation import notify_shell,notify_shortcut
		try:notify_shortcut(plan.paths.desktop,removed=True);notify_shell()
		except OSError as error:notices.append(str(error))
	return UninstallResult(tuple(removed),tuple(notices))
