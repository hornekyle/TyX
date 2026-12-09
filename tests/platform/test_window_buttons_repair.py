"""Verify guarded tracker repair without a Plasma session.

Guarded widget repair and actual tracker behavior, without a Plasma
session.
"""
from __future__ import annotations
from typing import Any


import json
from pathlib import Path
import shutil
import subprocess
import pytest
from tyx.platform.window_buttons_repair import MODEL, PLUGIN_ID, MARKER, TRACKER_FUNCTIONS, patch_model, repair_plan, apply_repair, run_repair

TRACKER='''import QtQuick 2.7
Item {
    id: plasmaTasksItem
    property Item lastActiveTaskItem: null
    TasksModel { id: tasksModel }
    Repeater {
        id: tasksRepeater
        delegate: Item {
            readonly property bool isActive: IsActive
            onIsActiveChanged: { if (isActive) plasmaTasksItem.lastActiveTaskItem = task; }
        }
    }
}
'''

@pytest.fixture
def installed(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> Any:
	"""Return the installed for the window buttons repair.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.

	Returns
	-------
	object
		The installed for the window buttons repair.
	"""
	monkeypatch.setenv('XDG_DATA_HOME',str(tmp_path/'user'))
	monkeypatch.setenv('XDG_DATA_DIRS',str(tmp_path/'system'))
	package=tmp_path/'system/plasma/plasmoids'/PLUGIN_ID
	(package/MODEL).parent.mkdir(parents=True)
	(package/MODEL).write_text(TRACKER)
	(package/'metadata.json').write_text(json.dumps({'KPlugin':{'Id':PLUGIN_ID,'Version':'test'}}))
	(package/'asset.txt').write_text('preserved')
	return package


def test_patch_preserves_handler_and_is_idempotent() -> None:
	"""Verify patch preserves handler and is idempotent."""
	patched=patch_model(TRACKER)
	assert MARKER in patched and 'onItemAdded:' in patched and 'onModelReset()' in patched
	assert 'onIsActiveChanged: { if (isActive)' in patched
	assert patch_model(patched)==patched
	with pytest.raises(ValueError):patch_model('unsupported')
	with pytest.raises(ValueError):patch_model(TRACKER.replace('id: tasksRepeater','id: tasksRepeater\n onItemAdded: custom()'))


def test_dry_run_and_backed_up_user_override(installed: Any,capsys: pytest.CaptureFixture[str]) -> None:
	"""Verify dry run and backed up user override.

	Parameters
	----------
	installed : object
		Test case installed supplied to this regression check.
	capsys : pytest.CaptureFixture[str]
		Fixture capturing standard output and standard error.
	"""
	run_repair();assert 'Dry run only' in capsys.readouterr().out
	plan=repair_plan();assert not plan['target'].exists()
	backup=apply_repair(plan)
	assert backup.read_text()==TRACKER
	assert (installed/MODEL).read_text()==TRACKER
	assert MARKER in (plan['target']/MODEL).read_text()
	assert (plan['target']/'asset.txt').read_text()=='preserved'
	assert not repair_plan()['changed']


def test_user_local_repair_stale_plan_and_backup(installed: Any) -> None:
	"""Verify user local repair stale plan and backup.

	Parameters
	----------
	installed : object
		Test case installed supplied to this regression check.
	"""
	plan=repair_plan();target=plan['target'];shutil.copytree(installed,target)
	plan=repair_plan();(target/MODEL).write_text(TRACKER+'\n// changed')
	with pytest.raises(ValueError,match='changed while'):apply_repair(plan)
	backup=apply_repair(repair_plan())
	assert backup.read_text().endswith('// changed')


def test_refuse_symlink_escape(installed: Any,tmp_path: Path) -> None:
	"""Verify refuse symlink escape.

	Parameters
	----------
	installed : object
		Test case installed supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	outside=tmp_path/'outside';shutil.copytree(installed/'contents',outside)
	shutil.rmtree(installed/'contents');(installed/'contents').symlink_to(outside,target_is_directory=True)
	with pytest.raises(ValueError,match='symbolic link'):apply_repair(repair_plan())
	assert (outside/'ui/PlasmaTasksModel.qml').read_text()==TRACKER


def test_actual_tracking_functions_recover_recreated_active_tasks() -> None:
	"""Verify actual tracking functions recover recreated active tasks."""
	node=shutil.which('node') or '/opt/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node'
	if not Path(node).exists():pytest.skip('Node unavailable')
	script='''const assert=require('assert');
let queue=new Set();
let Qt={callLater:fn=>queue.add(fn)};
let items=[];
let tasksRepeater={get count(){return items.length},itemAt:i=>items[i]};
let plasmaTasksItem={lastActiveTaskItem:null};
'''+TRACKER_FUNCTIONS+'''
plasmaTasksItem.TyXRefreshActiveTask=TyXRefreshActiveTask;
function refresh(){TyXQueueActiveTaskRefresh();TyXQueueActiveTaskRefresh();assert.equal(queue.size,1);for(let fn of queue)fn();queue.clear();}
let old={isActive:true};items=[old];refresh();assert.equal(plasmaTasksItem.lastActiveTaskItem,old);
let replacement={isActive:true};items=[replacement];refresh();assert.equal(plasmaTasksItem.lastActiveTaskItem,replacement);
replacement.isActive=false;refresh();assert.equal(plasmaTasksItem.lastActiveTaskItem,replacement);
let other={isActive:false};items=[replacement,other];other.isActive=true;refresh();assert.equal(plasmaTasksItem.lastActiveTaskItem,other);
items=[];refresh();assert.equal(plasmaTasksItem.lastActiveTaskItem,null);
'''
	subprocess.run([node,'-e',script],check=True,capture_output=True,text=True)
