"""Read-only PDF tabs, independent split controls and automatic refresh."""
from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING
import pytest
from tests.ui.test_gui import app, wait_for, pytestmark
from tests.services.test_pdf import make_pdf

if TYPE_CHECKING:
	from tyx.ui.app import Application


def test_pdf_tab_is_read_only_and_preserves_source_bytes(app: Application,tmp_path: Path) -> None:
	"""Verify PDF tab is read only and preserves source bytes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.pdf';make_pdf(path);before=path.read_bytes()
	app.deiconify();tab=app.open_path(path);pane=tab.pdf_pane
	wait_for(app,lambda:bool(pane.photos))
	assert tab.session.pdf.info and tab.document.read_only
	assert app.active_tab is tab and app.open_path(path) is tab and len(app.tabs)==1
	assert 'disabled' in app.toolbar_buttons['Save'].state()
	app.insert_text('forbidden');app.insert_equation()
	tab.document.replace(0,0,'forbidden')
	assert not tab.document.text and not tab.document.dirty
	assert app.save() and not app.save_as() and not app.save_to(path)
	with pytest.raises(ValueError):tab.document.save(path)
	assert path.read_bytes()==before
	service=tab.session.pdf;app.close_tab()
	assert service.closed


def test_pdf_split_modes_zoom_and_automatic_reload(app: Application,tmp_path: Path) -> None:
	"""Verify PDF split modes zoom and automatic reload.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.pdf';make_pdf(path,8)
	app.deiconify();tab=app.open_path(path);first=tab.pdf_pane
	wait_for(app,lambda:bool(first.photos))
	first.multiple.set(True);first.set_zoom(25);first.relayout()
	assert len(first.layout.rows[0])>1
	first.continuous.set(False);first.relayout()
	assert len(first.canvas.find_withtag('page'))==len(first.layout.rows[0])
	first.turn(1);assert first.current>=len(first.layout.rows[0])
	app.workspace.split('horizontal');app.update()
	second=app.active_view.pdf_pane
	wait_for(app,lambda:bool(second.photos))
	assert second.service is first.service and second is not first
	assert second.continuous.get() and not second.multiple.get()
	assert first.zoom_mode.get()=='30%' and second.zoom_mode.get()=='Fit page'
	before=first.service.version
	replacement=tmp_path/'new.pdf';make_pdf(replacement,2,(0,0,1));replacement.replace(path)
	wait_for(app,lambda:first.service.version>before)
	wait_for(app,lambda:len(first.layout.pages)==len(second.layout.pages)==2)
	assert first.current<2 and second.current<2
	app.new();assert not app.document.read_only
	assert 'disabled' not in app.toolbar_buttons['Save'].state()


def test_pdf_fit_modes_custom_zoom_and_single_page_scroll_region(app: Application,tmp_path: Path) -> None:
	"""Verify PDF fit modes custom zoom and single page scroll region.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'fit.pdf';make_pdf(path,4)
	app.deiconify();tab=app.open_path(path);pane=tab.pdf_pane
	wait_for(app,lambda:bool(pane.photos))
	for mode in ('Fit page','Fit width','Fit height'):
		pane.zoom_mode.set(mode);pane.zoom_changed();pane.relayout()
		if mode in ('Fit page','Fit width'):assert pane.layout.pages[0].width<=pane.canvas.winfo_width()-32+.01
		if mode in ('Fit page','Fit height'):assert pane.layout.pages[0].height<=pane.canvas.winfo_height()-32+.01
	pane.set_zoom(132.5);pane.relayout()
	assert pane.layout.scale==pytest.approx(130/75)
	continuous_height=float(pane.canvas.cget('scrollregion').split()[3])
	pane.continuous.set(False);pane.relayout()
	assert len(pane.canvas.find_withtag('page'))==1
	assert float(pane.canvas.cget('scrollregion').split()[3])<continuous_height
	pane.zoom_mode.set('bad zoom');pane.zoom_changed()
	wait_for(app,lambda:'percentage' in pane.message.cget('text'))
	assert not tab.document.dirty


def test_pdf_invalid_and_missing_rebuilds_keep_last_valid_view(app: Application,tmp_path: Path) -> None:
	"""Verify PDF invalid and missing rebuilds keep last valid view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'rebuild.pdf';make_pdf(path,3)
	app.deiconify();tab=app.open_path(path);pane=tab.pdf_pane;service=tab.session.pdf
	wait_for(app,lambda:bool(pane.photos));before=service.version
	path.write_bytes(b'incomplete build')
	wait_for(app,lambda:bool(service.error))
	assert service.version==before and pane.photos
	path.unlink();service.reload()
	wait_for(app,lambda:'No such file' in service.error or 'cannot find' in service.error)
	assert service.version==before
	make_pdf(path,1,(0,1,0))
	wait_for(app,lambda:service.version>before)
	wait_for(app,lambda:len(pane.layout.pages)==1 and bool(pane.photos))
	assert not service.error


def test_pdf_close_cancels_pending_view_callbacks(app: Application,tmp_path: Path) -> None:
	"""Verify PDF close cancels pending view callbacks.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'close.pdf';make_pdf(path)
	app.deiconify();tab=app.open_path(path);pane=tab.pdf_pane
	wait_for(app,lambda:bool(pane.photos))
	pane.schedule_layout();pending=pane.layout_timer
	pane.relayout()
	assert pending not in app.tk.splitlist(app.tk.call('after','info'))
	pane.schedule_paint();pending=pane.paint_timer
	pane.paint()
	assert pending not in app.tk.splitlist(app.tk.call('after','info'))
	pane.schedule_layout();pane.schedule_paint()
	pending=tuple(timer for timer in (pane.timer,pane.layout_timer,pane.paint_timer) if timer is not None)
	app.close_tab();app.update()
	remaining=app.tk.splitlist(app.tk.call('after','info'))
	assert all(timer not in remaining for timer in pending)


def test_pdf_can_be_the_initial_startup_document(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify PDF can be the initial startup document.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.app import Application
	monkeypatch.setenv('TYX_CONFIG_DIR',str(tmp_path/'config'))
	path=tmp_path/'startup.pdf';make_pdf(path,2)
	application=Application(path)
	try:
		application.deiconify()
		wait_for(application,lambda:bool(application.active_view.pdf_pane.photos))
		assert len(application.tabs)==1 and application.document.path==path
		assert application.document.read_only
	finally:application.destroy()


def test_pdf_controls_share_one_row_and_zoom_is_discrete(app: Application,tmp_path: Path) -> None:
	"""Verify PDF controls share one row and zoom is discrete.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'controls.pdf';make_pdf(path)
	app.deiconify();pane=app.open_path(path).pdf_pane
	wait_for(app,lambda:bool(pane.photos) and not pane.message.winfo_ismapped())
	assert pane.zoom_entry.master is pane.page_entry.master
	assert all(child.winfo_manager()=='pack' for child in pane.zoom_entry.master.winfo_children())
	values=pane.zoom_entry.cget('values')
	assert tuple(values)==('Fit page','Fit height','Fit width','70%','80%','90%','100%','110%','120%','130%')
	pane.zoom_mode.set('126%');pane.zoom_changed();pane.relayout()
	assert pane.percent==130 and pane.zoom_mode.get()=='130%'
	assert not pane.message.cget('text')


def test_ctrl_wheel_uses_placeholders_and_only_requests_final_zoom(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify ctrl wheel uses placeholders and only requests final zoom.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from types import SimpleNamespace
	path=tmp_path/'debounce.pdf';make_pdf(path)
	app.deiconify();pane=app.open_path(path).pdf_pane
	wait_for(app,lambda:bool(pane.photos))
	pane.set_zoom(100);pane.relayout();wait_for(app,lambda:bool(pane.photos))
	requests=[];request=pane.service.request
	def record(owner: object, tiles: tuple[tuple[int,float,int,int],...]) -> None:
		"""Record the PDF GUI.

		Parameters
		----------
		owner : object
			Object whose resource use is registered or being updated.
		tiles : tuple[tuple[int, float, int, int], ...]
			Test case tiles supplied to this regression check.
		"""
		if owner is pane:requests.append((pane.zooming,tiles))
		request(owner,tiles)
	monkeypatch.setattr(pane.service,'request',record)
	monkeypatch.setattr(pane,'ZOOM_DELAY_MS',500)
	first_timer=None
	for expected in (110,120,130):
		pane.wheel(SimpleNamespace(state=4,delta=120))
		assert pane.percent==expected and pane.zooming
		if first_timer is not None:assert first_timer not in app.tk.splitlist(app.tk.call('after','info'))
		first_timer=pane.zoom_timer
		app.update()
		assert pane.canvas.find_withtag('page') and not pane.canvas.find_withtag('tile')
		assert not pane.photos and not pane.service.requests.get(pane)
	assert requests and all(not tiles for zooming,tiles in requests if zooming)
	wait_for(app,lambda:not pane.zooming and bool(pane.photos))
	assert pane.zoom_mode.get()=='130%'
	assert all(tile[1]==pytest.approx(130/75) for tile in pane.visible_tiles)
	assert any(tiles for zooming,tiles in requests if not zooming)
	pane.wheel(SimpleNamespace(state=4,delta=-120))
	assert pane.percent==120
	pending=pane.zoom_timer;app.close_tab();app.update()
	assert pending not in app.tk.splitlist(app.tk.call('after','info'))


def test_pdf_controls_use_shared_split_header_and_scroll_when_narrow(app: Application,tmp_path: Path) -> None:
	"""Verify PDF controls use shared split header and scroll when narrow.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'header.pdf';make_pdf(path)
	app.deiconify();tab=app.open_path(path);pane=tab.pdf_pane
	wait_for(app,lambda:bool(pane.photos))
	assert pane.controls.master is tab.type_controls
	assert pane.reload_button.pack_info()['side']=='left'
	assert pane.reload_button.winfo_x()<pane.continuous_button.winfo_x()
	if not tab.control_slot.forward.winfo_ismapped():
		canvas=tab.control_slot.canvas
		assert all(widget.winfo_rootx()+widget.winfo_width()<=canvas.winfo_rootx()+canvas.winfo_width() for widget in pane.controls.winfo_children())
	assert tab.control_slot.master is tab.split_horizontal_control.master.master is tab.view_header
	control_center=pane.controls.winfo_rooty()+pane.controls.winfo_height()/2
	split_center=tab.split_horizontal_control.winfo_rooty()+tab.split_horizontal_control.winfo_height()/2
	assert abs(control_center-split_center)<=2
	assert pane.winfo_rooty()>=tab.view_header.winfo_rooty()+tab.view_header.winfo_height()
	app.workspace.split('horizontal');app.update()
	view=app.active_view;slot=view.control_slot
	wait_for(app,lambda:bool(view.pdf_pane.photos))
	assert slot.forward.winfo_ismapped() and slot.canvas.xview()[1]<1
	before=slot.canvas.xview()[0];slot.forward.invoke();app.update()
	assert slot.canvas.xview()[0]>before
	controls=view.pdf_pane.controls
	app.workspace.close_view(view);app.update()
	assert not controls.winfo_exists()


def test_pdf_wheel_changes_single_pages_and_rows(app: Application,tmp_path: Path) -> None:
	"""Verify PDF wheel changes single pages and rows.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from types import SimpleNamespace
	path=tmp_path/'wheel.pdf';make_pdf(path,8)
	app.deiconify();pane=app.open_path(path).pdf_pane
	wait_for(app,lambda:bool(pane.photos))
	pane.continuous.set(False);pane.relayout()
	pane.wheel(SimpleNamespace(state=0,delta=120));assert pane.current==0
	pane.wheel(SimpleNamespace(state=0,delta=-120));assert pane.current==1
	pane.wheel(SimpleNamespace(state=0,delta=120));assert pane.current==0
	for expected in (0,0,1):
		pane.wheel(SimpleNamespace(state=0,delta=-40));assert pane.current==expected
	pane.multiple.set(True);pane.set_zoom(30);pane.go(0)
	assert len(pane.layout.rows[0])>1
	expected=pane.layout.rows[1][0]
	pane.wheel(SimpleNamespace(state=0,delta=0),1);assert pane.current==expected
	pane.wheel(SimpleNamespace(state=0,delta=0),-1);assert pane.current==0
	pane.go(7);last=pane.current
	pane.wheel(SimpleNamespace(state=0,delta=-120));assert pane.current==last


def test_pdf_bookmarks_populate_outline_and_navigate_active_split(app: Application,tmp_path: Path) -> None:
	"""Verify PDF bookmarks populate outline and navigate active split.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.services.test_pdf import make_bookmarked_pdf
	path=tmp_path/'bookmarks.pdf';make_bookmarked_pdf(path)
	app.deiconify();tab=app.open_path(path);first=tab.pdf_pane
	panel=app.dock_host.panels['outline']
	wait_for(app,lambda:len(panel.bookmarks)==4 and bool(first.layout.pages))
	assert str(panel.tree.heading('#0','text'))=='Bookmark'
	assert 'disabled' not in panel.tree.state() and 'disabled' not in panel.goto_button.state()
	assert 'disabled' in app.toolbar_buttons['Reference'].state()
	assert panel.tree.parent('pdf/bookmark1')=='pdf/bookmark0'
	first.continuous.set(False);first.relayout()
	panel.tree.selection_set('pdf/bookmark1');panel.go();app.update()
	assert first.current==2 and first.page.get()=='3'
	app.workspace.split('horizontal');app.update();second=app.active_view.pdf_pane
	wait_for(app,lambda:bool(second.layout.pages))
	panel.tree.selection_set('pdf/bookmark2');panel.go();app.update()
	assert second.current==3 and first.current==2
	panel.tree.selection_set('pdf/bookmark3');panel.go()
	assert second.current==3 and 'does not point to a page' in app.status.get()
	panel.collapse_all();app.refresh_index();assert not panel.tree.item('pdf','open')
	replacement=tmp_path/'replacement.pdf';make_bookmarked_pdf(replacement,'Reloaded');replacement.replace(path)
	wait_for(app,lambda:any(item.title=='Reloaded' for item in panel.bookmarks.values()))
	assert not panel.tree.item('pdf','open')
	app.new();app.update()
	assert panel.bookmark_navigation is None and not panel.bookmarks and panel.tree.heading('#0','text')=='Heading'


def test_pdf_without_bookmarks_has_empty_outline_and_later_loads_bookmarks(app: Application,tmp_path: Path) -> None:
	"""Verify PDF without bookmarks has empty outline and later loads bookmarks.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.services.test_pdf import make_bookmarked_pdf
	path=tmp_path/'empty.pdf';make_pdf(path)
	app.deiconify();tab=app.open_path(path);panel=app.dock_host.panels['outline']
	wait_for(app,lambda:tab.session.pdf.info is not None and 'No bookmarks' in panel.diagnostics.cget('text'))
	assert not panel.bookmarks
	replacement=tmp_path/'new.pdf';make_bookmarked_pdf(replacement);replacement.replace(path)
	wait_for(app,lambda:len(panel.bookmarks)==4)
	panel.tree.selection_set('pdf/bookmark1');panel.tree.focus_force();app.update();panel.tree.event_generate('<Return>');app.update()
	assert tab.pdf_pane.current==2


def test_pdf_bookmark_position_is_respected_in_continuous_and_single_page(app: Application,tmp_path: Path) -> None:
	"""Verify PDF bookmark position is respected in continuous and single page.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.services.test_pdf import make_bookmarked_pdf
	path=tmp_path/'position.pdf';make_bookmarked_pdf(path)
	app.deiconify();tab=app.open_path(path);pane=tab.pdf_pane
	wait_for(app,lambda:bool(pane.layout.pages))
	pane.set_zoom(200)
	for continuous in (True,False):
		pane.continuous.set(continuous);pane.relayout();pane.go(2,(0,350));app.update()
		box=pane.layout.pages[2];top=pane.canvas.canvasy(0)+pane.offset
		assert abs(top+16-(box.y+350*pane.layout.scale))<=2
		assert pane.current==2


@pytest.mark.parametrize('rotated',[False,True])
def test_pdf_internal_links_follow_in_active_split_with_external_links_ignored(app: Application,tmp_path: Path,rotated: bool) -> None:
	"""Verify internal PDF links navigate only the active split.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	rotated : bool
		Whether to enable rotated for this operation.
	"""
	from types import SimpleNamespace
	from tests.services.test_pdf import make_linked_pdf
	path=tmp_path/'linked.pdf';make_linked_pdf(path,rotated)
	app.deiconify();tab=app.open_path(path);first=tab.pdf_pane
	wait_for(app,lambda:bool(first.layout.pages))
	app.workspace.split('horizontal');app.update();second=app.active_view.pdf_pane
	wait_for(app,lambda:bool(second.layout.pages))
	for continuous,multiple,zoom in ((True,False,100),(False,True,40),(False,False,200)):
		first.continuous.set(continuous);first.multiple.set(multiple);first.set_zoom(zoom);first.relayout();first.go(0)
		box=first.layout.pages[0];link=first.service.info.links[0][0]
		x=(link.rect[0]+link.rect[2])/2;y=(link.rect[1]+link.rect[3])/2
		first.canvas.xview_moveto(max(0,box.x+x*first.layout.scale-first.canvas.winfo_width()/2)/first.layout.width)
		x=box.x+x*first.layout.scale-first.canvas.canvasx(0);y=box.y-first.offset+y*first.layout.scale-first.canvas.canvasy(0)
		assert first.link_at(x,y)==link
		first.hover_link(SimpleNamespace(x=x,y=y));assert first.canvas.cget('cursor')=='hand2'
		app.workspace.focus(second.view)
		first.canvas.event_generate('<Button-1>',x=round(x),y=round(y));app.update()
		assert app.active_view is first.view and first.current==2 and second.current==0
		first.go(0);box=first.layout.pages[0]
		# URI/remote-file rectangles are absent from worker metadata.
		if not rotated:
			for source_y in (90,140):
				ex=box.x+50*first.layout.scale-first.canvas.canvasx(0);ey=box.y-first.offset+source_y*first.layout.scale-first.canvas.canvasy(0)
				assert first.link_at(ex,ey) is None
				assert first.follow_link(SimpleNamespace(x=ex,y=ey)) is None and first.current==0
