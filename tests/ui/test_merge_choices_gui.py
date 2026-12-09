"""Verify merge choices, Unicode ranges, undo and stale-file checks.

One-click choices, exact Unicode ranges, manual edits, undo and stale disk
checks.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


from tests.ui.test_gui import app,wait_for,pytestmark
from tests.ui.test_external_files_gui import loaded
from tyx.ui.dialogs.external import ExternalReview
from tyx.services.file_observer import read_snapshot
from tyx.core.merge import has_conflicts


def review(app: Application,tmp_path: Path,base: Any,mine: Any,disk: Any) -> Any:
	"""Review the merge choices GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	base : object
		Test case base supplied to this regression check.
	mine : object
		Test case mine supplied to this regression check.
	disk : object
		Test case disk supplied to this regression check.

	Returns
	-------
	object
		Fixture or simulated result consumed by the test.
	"""
	path=loaded(app,tmp_path,base)
	app.document.replace(0,len(base),mine);app.changed(0);path.write_text(disk)
	dialog=ExternalReview(app,app.active_tab,read_snapshot(path));dialog.deiconify();app.update()
	return path,dialog


def test_selected_change_buttons_mix_versions_without_changing_document_or_disk(app: Application,tmp_path: Path) -> None:
	"""Verify selected change buttons mix versions preserving document or disk.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	base='old\ncommon\nold2\n';mine='mine\ncommon\nsecond mine\n';disk='disk\ncommon\nsecond disk\n'
	path,dialog=review(app,tmp_path,base,mine,disk)
	choices=dialog.choices;assert len(choices.regions)==2
	assert choices.tree['columns']==('change','lines','result')
	for row,button in (('1',choices.disk_button),('2',choices.editor_button)):
		choices.tree.selection_set(row);button.invoke();app.update()
	assert dialog.merged.get('1.0','end-1c')=='disk\ncommon\nsecond mine\n'
	assert choices.tree.set('1','result')=='Disk' and choices.tree.set('2','result')=='Editor'
	assert app.document.text==mine and path.read_text()==disk
	dialog.accept();wait_for(app,lambda:not dialog.winfo_exists())
	assert app.document.text=='disk\ncommon\nsecond mine\n' and path.read_text()==disk


def test_choices_handle_unicode_deletion_manual_edits_and_undo(app: Application,tmp_path: Path) -> None:
	"""Verify choices handle unicode deletion manual edits and undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	base='😀 first\ncommon\nlast\n';mine='😀 edited\ncommon\n';disk='😀 disk\ncommon\nlast changed\n'
	_,dialog=review(app,tmp_path,base,mine,disk);choices=dialog.choices
	choices.choose('1','disk');choices.choose('2','editor')
	assert dialog.merged.get('1.0','end-1c')=='😀 disk\ncommon\n'
	choices.choose('2','disk');dialog.merged.edit_undo();choices.update_status()
	assert dialog.merged.get('1.0','end-1c')=='😀 disk\ncommon\n'
	choices.choose('2','disk')
	dialog.merged.insert('2.3',' MANUAL ')
	choices.choose('1','editor')
	assert dialog.merged.get('1.0','end-1c')=='😀 edited\ncom MANUAL mon\nlast changed\n'
	assert not has_conflicts(dialog.merged.get('1.0','end-1c'))
	dialog.cancel();app.update();assert choices.closed and choices.timer is None


def test_choice_cannot_bypass_disk_recheck_and_refresh_retains_decisions(app: Application,tmp_path: Path) -> None:
	"""Verify choice cannot bypass disk recheck and refresh retains decisions.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path,dialog=review(app,tmp_path,'a\ncommon\n','mine\ncommon\n','disk\ncommon\n')
	dialog.choices.choose('1','editor')
	path.write_text('disk\ncommon\nnew external\n');dialog.accept();wait_for(app,lambda:not dialog.busy)
	assert dialog.winfo_exists() and dialog.merged.get('1.0','end-1c')=='mine\ncommon\n'
	dialog.refresh_disk();wait_for(app,lambda:not dialog.busy)
	assert dialog.merged.get('1.0','end-1c')=='mine\ncommon\nnew external\n'
	dialog.cancel()
