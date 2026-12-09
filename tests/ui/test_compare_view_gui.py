"""Verify comparison colors, gap markers and linked scrolling.

Comparison backgrounds, gap markers, linked scrolling, cleanup and math
shortcut.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application


from tests.ui.test_gui import app, set_document, pytestmark
from tests.ui.test_external_files_gui import loaded
from tyx.ui.dialogs.external import ExternalReview
from tyx.services.file_observer import read_snapshot


def test_comparison_backgrounds_and_gaps_do_not_change_source(app: Application, tmp_path: Path) -> None:
	"""Verify comparison backgrounds and gaps do not change source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	mine = 'same\nlocal\nlast'
	disk = 'same\nremote\nextra\nlast'
	path = loaded(app, tmp_path, mine); path.write_text(disk)
	app.preferences.save(editor_colors={'merge_editor_background':'#aabbcc','merge_disk_background':'#ddeeff'})
	app.apply_editor_colors(app.preferences.editor_colors)
	dialog = ExternalReview(app, app.active_tab, read_snapshot(path)); dialog.deiconify(); app.update()
	assert dialog.mine.get('1.0','end-1c') == mine
	assert dialog.disk.get('1.0','end-1c') == disk
	assert dialog.mine.tag_cget('difference','background') == '#aabbcc'
	assert dialog.disk.tag_cget('difference','background') == '#ddeeff'
	assert 'difference' not in dialog.mine.tag_names('1.0')
	assert 'difference' in dialog.mine.tag_names('2.0')
	assert 'difference' not in dialog.mine.tag_names('3.0')
	assert 'difference' in dialog.disk.tag_names('3.0')
	for widget, count in ((dialog.mine,2),(dialog.disk,1)):
		gutter = widget.gap_gutter
		assert any(gutter.itemcget(item,'text') == f'+{count}' for item in gutter.find_all() if gutter.type(item)=='text')
	dialog.cancel();app.update()
	assert dialog.comparison.closed and dialog.comparison.timer is None


def test_scrolling_tracks_common_center_both_ways_and_scrollbar(app: Application,tmp_path: Path) -> None:
	"""Verify scrolling tracks common center both ways and scrollbar.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	lines = [f'common {i}\n' for i in range(250)]
	mine = ''.join(lines)
	disk = ''.join(lines[:50]) + 'inserted\n'*90 + ''.join(lines[50:])
	path = loaded(app,tmp_path,mine);path.write_text(disk)
	dialog = ExternalReview(app,app.active_tab,read_snapshot(path));dialog.deiconify();app.update()
	for source, peer, first, delta in ((dialog.mine,dialog.disk,100,90),(dialog.disk,dialog.mine,230,-90)):
		source.yview(f'{first}.0');app.update()
		center = int(source.index(f'@0,{source.winfo_height()//2}').split('.')[0])
		assert abs(source.dlineinfo(f'{center}.0')[1] - peer.dlineinfo(f'{center+delta}.0')[1]) <= 1
		views = (dialog.mine.yview(),dialog.disk.yview())
		app.update();app.update()
		assert views == (dialog.mine.yview(),dialog.disk.yview())
	dialog.disk.vertical_scrollbar.tk.call(dialog.disk.vertical_scrollbar.cget('command'),'moveto',.6)
	app.update()
	center = int(dialog.disk.index(f'@0,{dialog.disk.winfo_height()//2}').split('.')[0])
	assert abs(dialog.disk.dlineinfo(f'{center}.0')[1]-dialog.mine.dlineinfo(f'{center-90}.0')[1]) <= 1
	dialog.cancel()


def test_refresh_replaces_stale_decorations_and_handles_empty_file(app: Application,tmp_path: Path) -> None:
	"""Verify refresh replaces stale decorations and handles empty file.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path = loaded(app,tmp_path,'a\nb\n');path.write_text('a\nextra\nb\n')
	dialog = ExternalReview(app,app.active_tab,read_snapshot(path));dialog.deiconify();app.update()
	assert dialog.disk.tag_ranges('difference')
	path.write_text('a\nb\n')
	dialog.present('a\nb\n','a\nb\n',read_snapshot(path));app.update()
	assert not dialog.disk.tag_ranges('difference') and not dialog.mine.tag_ranges('difference')
	assert not dialog.mine.gap_gutter.find_all()
	dialog.present('','',read_snapshot(path));app.update()
	assert dialog.mine.get('1.0','end-1c') == ''
	assert dialog.mine.gap_gutter.find_all()
	dialog.comparison.schedule(0);dialog.cancel();app.update()


def test_ctrl_m_inserts_empty_inline_math_and_can_be_remapped(app: Application) -> None:
	"""Verify ctrl m inserts empty inline math and can be remapped.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Before after')
	app.editor.mark_set('insert','1.7');app.editor.focus_force();app.update()
	app.editor.event_generate('<Control-m>');app.update()
	assert app.document.text == 'Before $$after'
	assert app.draft is not None and app.draft.display_equation is False
	app.cancel_equation();set_document(app,'Other')
	app.shortcuts.configure({'inline_equation':'<Control-i>'})
	app.editor.focus_force();app.update()
	app.editor.event_generate('<Control-m>');app.update()
	assert app.document.text == 'Other'
	app.editor.event_generate('<Control-i>');app.update()
	assert '$$' in app.document.text and app.draft.display_equation is False
