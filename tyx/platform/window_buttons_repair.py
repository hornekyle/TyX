"""Opt-in, backed-up tracking repair for compatible Window Buttons plasmoids.

The stock tracker remembers a delegate on IsActiveChanged only. It may lose
that delegate on a model reset/recreation while the replacement is already
active. Resynchronizing after model/delegate events closes that tracking
gap. No KWin state is fabricated and no desktop process is restarted by
this tool.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import pathlib


import json
import os
from pathlib import Path
import re
import shutil
import tempfile

PLUGIN_ID='org.kde.windowbuttons'
MODEL=Path('contents/ui/PlasmaTasksModel.qml')
MARKER='// TyX Window Buttons tracking repair v1'
TRACKER_FUNCTIONS='''
    function TyXRefreshActiveTask() {
        var active = null;
        var previousStillPresent = false;
        for (var i = 0; i < tasksRepeater.count; ++i) {
            var candidate = tasksRepeater.itemAt(i);
            if (!candidate) continue;
            if (candidate === plasmaTasksItem.lastActiveTaskItem) previousStillPresent = true;
            if (candidate.isActive) { active = candidate; break; }
        }
        if (active) plasmaTasksItem.lastActiveTaskItem = active;
        else if (!previousStillPresent) plasmaTasksItem.lastActiveTaskItem = null;
    }
    function TyXQueueActiveTaskRefresh() {
        Qt.callLater(plasmaTasksItem.TyXRefreshActiveTask);
    }
'''
CONNECTIONS='''
    Connections {
        target: tasksModel
        ignoreUnknownSignals: true
        function onActiveTaskChanged() { plasmaTasksItem.TyXQueueActiveTaskRefresh(); }
        function onDataChanged() { plasmaTasksItem.TyXQueueActiveTaskRefresh(); }
        function onRowsInserted() { plasmaTasksItem.TyXQueueActiveTaskRefresh(); }
        function onRowsRemoved() { plasmaTasksItem.TyXQueueActiveTaskRefresh(); }
        function onModelReset() { plasmaTasksItem.TyXQueueActiveTaskRefresh(); }
    }
'''


def patch_model(source: str) -> str:
	"""Patch only the recognized task tracker, preserving its existing features.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.

	Returns
	-------
	str
		Patched tracker source, unchanged when the supported repair is
		already present.
	"""
	if MARKER in source:return source
	for pattern in (r'\bid:\s*plasmaTasksItem\b',r'\bid:\s*tasksModel\b',r'\bid:\s*tasksRepeater\b',r'\breadonly\s+property\s+bool\s+isActive\b',r'\bonIsActiveChanged\s*:'):
		if len(re.findall(pattern,source))!=1:raise ValueError('Unsupported Window Buttons tracker; no files were changed.')
	if re.search(r'\bonItem(?:Added|Removed)\s*:',source):raise ValueError('Tracker already has custom delegate handlers; no files were changed.')
	anchor=re.search(r'\bproperty\s+Item\s+lastActiveTaskItem\s*:\s*null[^\S\r\n]*;?[^\S\r\n]*\r?\n',source)
	if not anchor:raise ValueError('Unsupported active-task declaration; no files were changed.')
	insert='    '+MARKER+'\n'+TRACKER_FUNCTIONS+CONNECTIONS
	source=source[:anchor.end()]+insert+source[anchor.end():]
	source=re.sub(r'(\bid:\s*tasksRepeater\b[^\S\r\n]*\r?\n)',r'\1        onItemAdded: plasmaTasksItem.TyXQueueActiveTaskRefresh()\n        onItemRemoved: plasmaTasksItem.TyXQueueActiveTaskRefresh()\n',source,count=1)
	return source


def data_home() -> pathlib.Path:
	"""Return the data home for the window buttons repair.

	Returns
	-------
	pathlib.Path
		The data home for the window buttons repair.
	"""
	path=Path(os.environ.get('XDG_DATA_HOME',''))
	return path if path.is_absolute() else Path.home()/'.local/share'


def repair_plan(source_root: str | Path | None=None) -> dict[str, bool|pathlib.Path|str]:
	"""Find a supported installed widget, preferring the current user override.

	Parameters
	----------
	source_root : str or pathlib.Path, optional
		Installed Window Buttons widget directory; auto-detected when
		omitted.

	Returns
	-------
	dict
		Resolved source/target paths, patched source, version and change
		status.
	"""
	target=data_home()/'plasma/plasmoids'/PLUGIN_ID
	if source_root is None:
		bases=[data_home()]+[Path(value) for value in os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(os.pathsep) if value and Path(value).is_absolute()]
		candidates=[base/'plasma/plasmoids'/PLUGIN_ID for base in bases]
		source_root=next((path for path in candidates if (path/MODEL).is_file()),None)
	if source_root is None:raise ValueError('Compatible org.kde.windowbuttons widget not found. Use --window-buttons-path with its package directory, or provide the widget ID/version for investigation.')
	source_root=Path(source_root).expanduser().resolve();source=(source_root/MODEL).read_text(encoding='utf-8')
	patched=patch_model(source)
	if target.is_symlink() or (target/MODEL).is_symlink():raise ValueError('User widget target is a symbolic link; refusing to overwrite it.')
	version='unknown'
	try:
		meta=json.loads((source_root/'metadata.json').read_text(encoding='utf-8')).get('KPlugin',{})
		if meta.get('Id',PLUGIN_ID)!=PLUGIN_ID:raise ValueError('That package has a different widget ID; no files were changed.')
		version=meta.get('Version','unknown')
	except (OSError,json.JSONDecodeError):pass
	return dict(source=source_root,target=target,text=patched,changed=patched!=source,version=version)


def apply_repair(plan: dict[str, bool|pathlib.Path|str]) -> Path | None:
	"""Install a user-local override or patch it atomically, retaining a backup.

	Parameters
	----------
	plan : dict
		Repair plan returned by ``repair_plan``, including source, target
		and patched text.

	Returns
	-------
	pathlib.Path or None
		Backup file created for an existing override, if one was needed.
	"""
	if not plan['changed']:return None
	source=plan['source'];target=plan['target'];new=not target.exists();stage=None
	try:
		if new:
			target.parent.mkdir(parents=True,exist_ok=True)
			stage=Path(tempfile.mkdtemp(prefix='.tyx-window-buttons-',dir=target.parent))
			shutil.copytree(source,stage,dirs_exist_ok=True,symlinks=True)
			working=stage
		else:
			if target.resolve()!=source:raise ValueError('A different user-local widget already exists; no files were changed.')
			working=target
		path=working/MODEL
		if path.is_symlink() or not path.resolve().is_relative_to(working.resolve()):raise ValueError('Widget model escapes its package through a symbolic link; refusing to overwrite it.')
		# Recheck the source just before writing, so intervening edits are not lost.
		current=path.read_text(encoding='utf-8')
		if patch_model(current)!=plan['text']:raise ValueError('The widget changed while the repair was being prepared; run the command again.')
		fd,name=tempfile.mkstemp(prefix='PlasmaTasksModel.qml.tyx-backup-',suffix='.bak',dir=path.parent);os.close(fd)
		backup=Path(name);shutil.copy2(path,backup)
		fd,name=tempfile.mkstemp(prefix='.tyx-model-',dir=path.parent);temporary=Path(name)
		try:
			with os.fdopen(fd,'w',encoding='utf-8',newline='') as stream:stream.write(plan['text'])
			shutil.copymode(path,temporary);os.replace(temporary,path)
		finally:temporary.unlink(missing_ok=True)
		if new:
			relative=backup.relative_to(stage)
			if target.exists():raise ValueError('A user-local widget appeared during repair; no existing files were changed.')
			os.rename(stage,target);stage=None;backup=target/relative
		return backup
	finally:
		if stage is not None:shutil.rmtree(stage)


def run_repair(*,apply: bool=False,source_root: str | Path | None=None) -> None:
	"""Run repair.

	Parameters
	----------
	apply : bool, optional
		Whether to enable apply for this operation.
	source_root : str | Path | None, optional
		Source root used by this operation.
	"""
	plan=repair_plan(source_root)
	print(f'Widget: {PLUGIN_ID} (version {plan["version"]})\nSource: {plan["source"]}\nUser-local target: {plan["target"]}')
	if not plan['changed']:print('Tracking repair is already installed.');return
	if not apply:
		print('Recognized active-task tracker. Dry run only; no files changed.\nAdd --apply to install the backed-up repair.');return
	backup=apply_repair(plan)
	print(f'Tracking repair installed. Backup: {backup}\nReload the widget or restart your Plasma session when convenient. Plasma has not been restarted automatically.')
