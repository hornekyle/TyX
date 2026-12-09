"""Unchanged gutter presentation and rendered equation lifetimes stay stable."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


import pytest
from tkinter import ttk

from tests.ui.test_gui import app,set_document,wait_for,pytestmark


def test_plain_typing_does_not_recreate_gutter_items_or_rescan_source(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify plain typing does not recreate gutter items or rescan source.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();set_document(app,'First line $x$ end\nSecond\nThird\n')
	wait_for(app,lambda: all(card.populated for card in app.preview_bindings));app.update()
	gutter=app.gutter;gutter.redraw();items=gutter.find_all()
	from tyx.ui.editor import gutter as module
	finditer=module.re.finditer
	def scan(pattern: Any,source: str,*args: Any,**kw: Any) -> Any:
		"""Scan the quality pass GUI.

		Parameters
		----------
		pattern : object
			Pattern used to recognize matching source content.
		source : str
			Source text or source resource consumed by the operation.
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kw : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if pattern=='\n':assert len(source)<20,'Full source scan during a local edit'
		return finditer(pattern,source,*args,**kw)
	monkeypatch.setattr(module.re,'finditer',scan)
	app.editor.insert('1.2','abc');app.update();gutter.redraw()
	assert gutter.find_all()==items
	app.editor.insert('1.2','\n');app.update();gutter.redraw()
	assert len(gutter.find_withtag('line_number'))==5
	assert [gutter.itemcget(item,'text') for item in gutter.find_withtag('line_number')]==['1','2','3','4','5']


def test_idle_polls_keep_equation_images_and_cache_containers(app: Application) -> None:
	"""Verify idle polls keep equation images and cache containers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();set_document(app,'Before $x$ after $y$ end')
	wait_for(app,lambda: all(card.populated for card in app.preview_bindings));app.update()
	pins=app.rendered_results;photos=app.photos
	images=[str(card.widget.cget('image')) for card in app.preview_bindings]
	# Eviction of worker results must not release images owned by live cards.
	app.renderer.cache.clear()
	for _ in range(4):
		app.after_cancel(app.poll_id);app.poll();app.update()
	assert app.rendered_results is pins and app.photos is photos
	assert [str(card.widget.cget('image')) for card in app.preview_bindings]==images
	set_document(app,'No equations');app.after_cancel(app.poll_id);app.poll();app.update()
	assert not pins and not photos


def test_plain_typing_does_not_rebuild_global_render_queue(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify plain typing does not rebuild global render queue.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();set_document(app,'Ordinary prose $x$ after\n#figure(caption:[Text])[Ordinary body $y$ after]')
	calls=[];queue=app.queue_rendering
	def request(*args: Any,**kwargs: Any) -> Any:
		"""Request the quality pass GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		calls.append(1);return queue(*args,**kwargs)
	monkeypatch.setattr(app,'queue_rendering',request)
	app.editor.insert('1.3','new');app.update()
	assert calls==[]
	app.open_component(app.document.index.figures[0].span);app.update();calls.clear()
	app.draft.body.editor.insert('1.3','new');app.update()
	assert calls==[]
	app.draft.body.editor.insert('1.3','$');app.update()
	assert calls


def test_final_build_chunk_and_exit_status_update_panel_once(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify final build chunk and exit status update panel once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	monkeypatch.setattr(app.builder,'poll',lambda:(0,''))
	monkeypatch.setattr(app.builder,'drain',lambda:'last line\n')
	updates=[];monkeypatch.setattr(app,'update_build_output',lambda:updates.append(app.build_output))
	app.after_cancel(app.poll_id);app.poll()
	assert updates==['last line\n\nProcess exited with status 0.\n']


def test_streamed_build_output_appends_without_materializing_old_log(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify streamed build output appends without materializing old log.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.build_output='Initial log\n';app.update_build_output()
	panel=app.build_panel
	def no_replace(output: str) -> None:
		"""Return the no replace for the quality pass GUI.

		Parameters
		----------
		output : str
			Test case output supplied to this regression check.
		"""
		raise AssertionError('Streaming replaced or compared the complete log')
	monkeypatch.setattr(panel,'set_output',no_replace)
	monkeypatch.setattr(app.builder,'poll',lambda:None)
	chunks=iter(['first α\n','second\n'])
	monkeypatch.setattr(app.builder,'drain',lambda:next(chunks))
	app.builds.poll();app.builds.poll()
	assert app.build_output==panel.output==panel.text.get('1.0','end-1c')=='Initial log\nfirst α\nsecond\n'
	monkeypatch.undo()
	app.build_output='New build\n';app.update_build_output()
	assert panel.text.get('1.0','end-1c')=='New build\n'


@pytest.mark.parametrize('theme',['TyX','KDE Plasma'])
@pytest.mark.parametrize('kind',['equation','figure'])
def test_opening_components_does_not_restyle_or_rescan_window(app: Application,monkeypatch: pytest.MonkeyPatch,theme: str,kind: str) -> None:
	"""Verify opening components does not restyle or rescan window.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	theme : str
		Test case theme supplied to this regression check.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	app.deiconify();app.style.theme_use(theme)
	monkeypatch.setattr(app,'queue_rendering',lambda *args:None)
	set_document(app,'Before $x$ after\n#figure(caption: [Caption])[Body $y$]\n'+'Prose $z$\n'*30)
	wait_for(app,lambda:app.kde_theme.selected==(theme=='KDE Plasma'))
	app.update();scans=[];surfaces=[];styles=[]
	refresh=app.kde_theme.refresh_geometry;surface_refresh=app.theme_surfaces.refresh
	def geometry() -> None:
		"""Return the geometry for the quality pass GUI."""
		scans.append(1);refresh()
	def colors() -> None:
		"""Return the colors for the quality pass GUI."""
		surfaces.append(1);surface_refresh()
	configure=ttk.Style.configure;mapping=ttk.Style.map
	def configure_style(self: ttk.Style,name: str,**kwargs: Any) -> Any:
		"""Configure the style.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if kwargs:styles.append(name)
		return configure(self,name,**kwargs)
	def map_style(self: ttk.Style,name: str,query_opt: str | None=None,**kwargs: Any) -> Any:
		"""Map the style.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		query_opt : str | None, optional
			Test case query opt supplied to this regression check.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if kwargs:styles.append(name)
		return mapping(self,name,query_opt,**kwargs)
	monkeypatch.setattr(app.kde_theme,'refresh_geometry',geometry)
	monkeypatch.setattr(app.theme_surfaces,'refresh',colors)
	monkeypatch.setattr(ttk.Style,'configure',configure_style);monkeypatch.setattr(ttk.Style,'map',map_style)
	span=app.document.index.equations[0] if kind=='equation' else app.document.index.figures[0].span
	app.open_component(span);app.update();draft=app.draft
	for _ in range(3):draft.fit_to_editor();app.update()
	assert not scans and not surfaces and not styles
	assert app.draft is draft and draft.winfo_width()>1 and draft.winfo_height()>1
	if kind=='figure':
		draft.body.open_equation(draft.body.document.index.equations[0]);app.update()
		assert not scans and not surfaces and not styles
