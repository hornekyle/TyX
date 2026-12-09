"""External modifications never silently replace editor text or inline drafts."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest
	import tkinter as tk


from tests.ui.test_gui import app,wait_for,pytestmark
from tyx.services.file_observer import read_snapshot
from tyx.ui.dialogs.external import ExternalReview


def loaded(app: Application,tmp_path: Path,text: str='First\nSecond\n') -> Any:
	"""Return the loaded for the external files GUI.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	text : str, optional
		Text to inspect, display or transform.

	Returns
	-------
	object
		The loaded for the external files GUI.
	"""
	path=tmp_path/'main.typ';path.write_text(text);app.open_path(path)
	app.deiconify();app.update();return path


def changed(app: Application,path: str | Path,text: str) -> None:
	"""Propagate external files GUI changes to dependent state and views.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	path : str | Path
		Filesystem path of the file or directory being processed.
	text : str
		Text to inspect, display or transform.
	"""
	path.write_text(text);app.external_files.check_now()
	wait_for(app,lambda: app.active_tab.external_change is not None)


def test_background_notice_keep_editing_and_reload_undo(app: Application,tmp_path: Path) -> None:
	"""Verify background notice keep editing and reload undo.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=loaded(app,tmp_path);tab=app.active_tab
	changed(app,path,'External\nSecond\n')
	assert app.document.text=='First\nSecond\n' and not app.document.dirty
	assert tab.external_banner.winfo_ismapped() and '[disk]' in app.title()
	tab.external_banner.pack_forget();assert tab.external_change is not None
	app.editor.focus_force();app.reload_disk(tab)
	wait_for(app,lambda: app.document.text.startswith('External'))
	assert not app.document.dirty and tab.external_change is None
	assert app.focus_get() is app.editor
	app.undo();assert app.document.text=='First\nSecond\n' and app.document.dirty


def test_dirty_reload_decline_and_inline_draft_are_preserved(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify dirty reload decline and inline draft are preserved.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui import app as module
	path=loaded(app,tmp_path,'First $x$ end')
	app.editor.insert('1.2','local');local=app.document.text
	changed(app,path,'External $y$ end')
	monkeypatch.setattr(module.messagebox,'askyesno',lambda *a,**k:False)
	app.reload_disk(app.active_tab);wait_for(app,lambda:not app.external_files.actions)
	app.update();assert app.document.text==local
	app.open_equation(app.document.index.equations[0]);draft=app.draft
	draft.code.insert('1.1','z');value=draft.value
	messages=[];monkeypatch.setattr(module.messagebox,'showinfo',lambda *a,**k:messages.append(a))
	app.reload_disk(app.active_tab);app.review_disk(app.active_tab)
	assert len(messages)==2 and app.draft is draft and draft.value==value and app.document.text==local


def test_review_merge_preserves_enter_and_requires_save(app: Application,tmp_path: Path) -> None:
	"""Verify review merge preserves enter and requires save.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=loaded(app,tmp_path,'one\ntwo\nthree\n');tab=app.active_tab
	app.document.replace(0,3,'ONE');app.changed(0)
	path.write_text('one\ntwo\nTHREE\n')
	dialog=ExternalReview(app,tab,read_snapshot(path));dialog.deiconify();app.update()
	assert dialog.merged.get('1.0','end-1c')=='ONE\ntwo\nTHREE\n'
	dialog.book.select(1);dialog.merged.focus_force();dialog.merged.mark_set('insert','end-1c');app.update()
	dialog.merged.event_generate('<KeyPress>',keysym='Return');app.update()
	assert dialog.winfo_exists() and dialog.merged.get('1.0','end-1c').endswith('\n\n')
	dialog.accept();wait_for(app,lambda:not dialog.winfo_exists())
	assert app.document.text=='ONE\ntwo\nTHREE\n\n' and app.document.dirty
	assert path.read_text()=='one\ntwo\nTHREE\n'
	assert app.save_to(path) and path.read_text()==app.document.text


def test_review_rechecks_disk_and_refresh_preserves_manual_merge(app: Application,tmp_path: Path) -> None:
	"""Verify review rechecks disk and refresh preserves manual merge.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=loaded(app,tmp_path,'a\nb\nc\n');tab=app.active_tab
	app.document.replace(0,1,'A');app.changed(0);path.write_text('a\nB\nc\n')
	dialog=ExternalReview(app,tab,read_snapshot(path));dialog.deiconify();app.update()
	dialog.merged.insert('end-1c','manual\n');value=dialog.merged.get('1.0','end-1c')
	path.write_text('a\nB\nC\n');dialog.accept()
	wait_for(app,lambda:not dialog.busy)
	assert dialog.winfo_exists() and dialog.merged.get('1.0','end-1c')==value
	assert app.document.text=='A\nb\nc\n'
	dialog.refresh_disk();wait_for(app,lambda:not dialog.busy)
	assert 'manual\n' in dialog.merged.get('1.0','end-1c')
	assert 'C\n' in dialog.merged.get('1.0','end-1c')
	dialog.accept();wait_for(app,lambda:not dialog.winfo_exists())
	assert app.document.text=='A\nB\nC\nmanual\n'


def test_overlapping_merge_cannot_be_applied_with_markers(app: Application,tmp_path: Path) -> None:
	"""Verify overlapping merge cannot be applied with markers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=loaded(app,tmp_path,'old\n');app.document.replace(0,3,'mine');app.changed(0);path.write_text('theirs\n')
	dialog=ExternalReview(app,app.active_tab,read_snapshot(path));dialog.deiconify();app.update()
	dialog.accept();assert dialog.winfo_exists() and not dialog.busy
	assert app.document.text=='mine\n'
	dialog.merged.delete('1.0','end');dialog.merged.insert('1.0','resolved\n');dialog.accept()
	wait_for(app,lambda:not dialog.winfo_exists())
	assert app.document.text=='resolved\n' and path.read_text()=='theirs\n'


def test_unopened_include_index_updates_and_self_save_is_not_reported(app: Application,tmp_path: Path) -> None:
	"""Verify unopened include index updates and self save is not reported.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	part=tmp_path/'part.typ';part.write_text('= Old <old>\n')
	path=loaded(app,tmp_path,'#include "part.typ"\nMain\n')
	part.write_text('= New <new>\n');app.external_files.check_now()
	wait_for(app,lambda:any(label.name=='new' for doc in app.project_documents for label in doc.index.labels))
	assert app.active_tab.external_change is None
	app.editor.insert('end-1c','mine');assert app.save_to(path)
	app.external_files.check_now()
	wait_for(app,lambda:app.external_files.future is None)
	assert app.active_tab.external_change is None


def test_removed_file_requires_explicit_recreate(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify removed file requires explicit recreate.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui import app as module
	path=loaded(app,tmp_path,'keep me');tab=app.active_tab;path.unlink();app.external_files.check_now()
	wait_for(app,lambda:tab.external_change is not None and tab.external_change.missing)
	assert not path.exists() and app.document.text=='keep me'
	monkeypatch.setattr(module.messagebox,'askyesno',lambda *a,**k:True)
	app.recreate_disk(tab);wait_for(app,lambda:path.exists())
	assert path.read_text()=='keep me' and tab.external_change is None


def test_inactive_tab_notice_does_not_change_active_document(app: Application,tmp_path: Path) -> None:
	"""Verify inactive tab notice does not change active document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	one=loaded(app,tmp_path,'first');first=app.active_tab
	two=tmp_path/'other.typ';two.write_text('second');app.open_path(two);second=app.active_tab
	one.write_text('external first');app.external_files.check_now()
	wait_for(app,lambda:first.external_change is not None)
	assert app.active_tab is second and app.document.text=='second'
	app.reload_disk(first);wait_for(app,lambda:first.document.text=='external first')
	assert app.active_tab is second and second.document.text=='second'


def test_invalid_utf8_notice_recovers_without_replacing_buffer(app: Application,tmp_path: Path) -> None:
	"""Verify invalid utf8 notice recovers without replacing buffer.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=loaded(app,tmp_path,'safe text');tab=app.active_tab
	path.write_bytes(b'\xff');app.external_files.check_now()
	wait_for(app,lambda:tab.external_change is not None and bool(tab.external_change.error))
	assert app.document.text=='safe text'
	path.write_text('safe text');app.external_files.check_now()
	wait_for(app,lambda:tab.external_change is None)


def test_slow_disk_read_runs_off_ui_thread_and_stale_tab_callbacks_are_dropped(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify slow disk read runs off UI thread.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import threading
	from tyx.ui.controllers import external_files as module
	loaded(app,tmp_path,'saved');started=threading.Event();release=threading.Event();read=module.read_snapshot
	def slow(path: str | Path) -> Any:
		"""Return the slow for the external files GUI.

		Parameters
		----------
		path : str | Path
			Filesystem path of the file or directory being processed.

		Returns
		-------
		object
			The slow for the external files GUI.
		"""
		assert threading.current_thread() is not threading.main_thread()
		started.set();release.wait(5);return read(path)
	monkeypatch.setattr(module,'read_snapshot',slow);received=[]
	try:
		app.external_files.read(app.active_tab,received.append)
		wait_for(app,started.is_set)
		processed=[];app.after_idle(lambda:processed.append(True));app.update()
		assert processed and not received
		app.close_tab();release.set()
		wait_for(app,lambda:not app.external_files.actions)
		assert not received
	finally:release.set()


def test_action_read_does_not_apply_old_path_after_save_as(app: Application,tmp_path: Path) -> None:
	"""Verify action read does not apply old path after save as.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	loaded(app,tmp_path,'saved');received=[]
	app.external_files.read(app.active_tab,received.append)
	new=tmp_path/'new.typ';assert app.save_to(new)
	wait_for(app,lambda:bool(received))
	assert received[0].error and received[0].path==new
	assert app.document.path==new and app.document.text=='saved'


def test_review_cannot_apply_to_document_renamed_after_review_started(app: Application,tmp_path: Path) -> None:
	"""Verify review cannot apply to document renamed after review started.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=loaded(app,tmp_path,'saved\n');tab=app.active_tab
	dialog=ExternalReview(app,tab,read_snapshot(path));dialog.deiconify();app.update()
	dialog.merged.insert('end-1c','manual merge\n')
	new=tmp_path/'renamed.typ';assert app.save_to(new)
	dialog.accept();wait_for(app,lambda:not dialog.busy)
	assert dialog.winfo_exists() and app.document.text=='saved\n'
	assert 'manual merge' in dialog.merged.get('1.0','end-1c')
	assert new.read_text()=='saved\n'
	dialog.cancel()


def test_file_menu_review_is_single_modal_and_monitor_callbacks_keep_running(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify file menu review is single modal and monitor callbacks keep running.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=loaded(app,tmp_path,'saved\n');tab=app.active_tab;shown=[]
	original=ExternalReview.show
	def show(window: tk.Misc) -> Any:
		"""Show the external files GUI.

		Parameters
		----------
		window : tk.Misc
			Test case window supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		shown.append(window)
		app.after(30,lambda:app.external_files.read(tab,lambda snapshot:window.cancel()))
		return original(window)
	monkeypatch.setattr(ExternalReview,'show',show)
	app.review_disk(tab);app.review_disk(tab)
	wait_for(app,lambda:bool(shown) and not shown[0].winfo_exists())
	assert len(shown)==1 and not tab.external_review_pending and tab.external_review_window is None
	assert not app.external_files.actions and not app.external_files.deliveries
