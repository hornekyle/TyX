from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app,set_document,wait_for,pytestmark
from tyx.ui.themes.kde import PLASMA, DEFAULTS


def test_live_plasma_colors_persist_and_preserve_document(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify live plasma colors persist and preserve document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	config=tmp_path/'kde';config.mkdir();file=config/'kdeglobals'
	monkeypatch.setenv('XDG_CONFIG_HOME',str(config))
	file.write_text('[Colors:Window]\nBackgroundNormal=30,31,32\nForegroundNormal=235,236,237\n[Colors:View]\nBackgroundNormal=20,21,22\n')
	set_document(app,'Body `raw` $x$')
	wait_for(app,lambda:all(card.populated for card in app.preview_bindings))
	image=app.preview_bindings[0].widget.cget('image')
	background=app.editor.cget('background');source=app.document.text
	dialog=app.show_preferences('Appearance');dialog.theme.set(PLASMA);assert dialog.apply(True)
	wait_for(app,lambda:app.style.lookup('TFrame','background')=='#1e1f20')
	assert app.style.lookup('Treeview','background')=='#141516'
	assert app.editor.cget('background')==background and app.document.text==source
	file.write_text('[Colors:Window]\nBackgroundNormal=220,221,222\nForegroundNormal=10,11,12\n')
	wait_for(app,lambda:app.style.lookup('TFrame','background')=='#dcddde')
	assert app.document.text==source and app.preferences.theme==PLASMA
	assert app.preview_bindings[0].widget.cget('image')==image
	app.style.theme_use('BeOS');app.kde_theme.refresh()
	wait_for(app,lambda:app.kde_theme.selected is False)
	assert app.style.lookup('TFrame','background')=='#d8d8d8'


def test_plasma_backgrounds_persist_through_widget_states_and_font_updates(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify plasma backgrounds persist through widget states and font updates.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tkinter import ttk
	config=tmp_path/'colors';config.mkdir();path=config/'kdeglobals'
	monkeypatch.setenv('XDG_CONFIG_HOME',str(config))
	path.write_text('[Colors:Window]\nBackgroundNormal=31,32,33\nForegroundNormal=240,241,242\n[General]\nfont=DejaVu Sans,12,-1,5,50,0\n')
	app.style.theme_use(PLASMA);app.kde_theme.refresh()
	wait_for(app,lambda:app.style.lookup('TFrame','background')=='#1f2021')
	for kind in ('TCheckbutton','TRadiobutton','TLabel','TFrame'):
		for state in ((),('active',),('disabled',),('selected',)):
			assert app.style.lookup(kind,'background',state)=='#1f2021'
	assert app.cget('background')=='#1f2021'
	path.write_text('[Colors:Window]\nBackgroundNormal=31,32,33\nForegroundNormal=240,241,242\n[General]\nfont=DejaVu Sans,20,-1,5,50,0\n')
	wait_for(app,lambda:app.kde_theme.ui_font.cget('size')==20)
	assert app.cget('background')=='#1f2021'
	assert int(app.style.lookup('Treeview','rowheight'))>=app.kde_theme.ui_font.metrics('linespace')+4
	app.style.theme_use('BeOS');app.kde_theme.refresh()
	wait_for(app,lambda:app.cget('background')=='#d8d8d8')
	app.style.theme_use(PLASMA);app.kde_theme.refresh()
	wait_for(app,lambda:app.cget('background')=='#1f2021')
	assert app.style.lookup('TCheckbutton','background',('active',))=='#1f2021'


def test_preferences_tabs_fit_large_desktop_font_and_resize_live(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify preferences tabs fit large desktop font and resize live.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tkinter import font
	app.deiconify()
	config=tmp_path/'fonts';config.mkdir();path=config/'kdeglobals'
	monkeypatch.setenv('XDG_CONFIG_HOME',str(config))
	path.write_text('[General]\nfont=DejaVu Sans,18,-1,5,50,0\n')
	app.style.theme_use(PLASMA);app.kde_theme.refresh()
	wait_for(app,lambda:app.kde_theme.ui_font.cget('size')==18)
	dialog=app.show_preferences('Appearance');app.update()
	def assert_captions_fit() -> None:
		"""Return the assert captions fit for the kde theme GUI."""
		notebook=dialog.notebook
		face=font.Font(root=app,font=app.style.lookup('TNotebook.Tab','font'))
		for i,tab in enumerate(notebook.tabs()):
			points=[]
			if app.style.lookup('Preferences.TNotebook','tabposition')=='nw':
				for x in range(notebook.winfo_width()):
					try:
						if notebook.index(f'@{x},10')==i:points.append(x)
					except Exception:pass
				assert points and max(points)-min(points)+1>=face.measure(notebook.tab(tab,'text'))
			else:
				# Clam aligns vertical tabs along their right edge.
				edge=[]
				for x in range(notebook.winfo_width()):
					try:
						if notebook.index(f'@{x},10')==0:edge.append(x)
					except Exception:pass
				x=max(edge)-4
				for y in range(notebook.winfo_height()):
					try:
						if notebook.index(f'@{x},{y}')==i:points.append(y)
					except Exception:pass
				assert points and max(points)-min(points)+1>=face.metrics('linespace')
	assert_captions_fit()
	path.write_text('[General]\nfont=DejaVu Sans,30,-1,5,50,0\n')
	wait_for(app,lambda:app.kde_theme.ui_font.cget('size')==30);app.update()
	assert_captions_fit()
	# Exercise the narrow-screen fallback even on hosts whose X fonts
	# substitute a fixed-size face for the requested large desktop font.
	monkeypatch.setattr(dialog,'winfo_screenwidth',lambda:480)
	dialog.fit_interface();app.update();assert_captions_fit()
	assert app.style.lookup('Preferences.TNotebook','tabposition')=='wn'
	dialog.destroy()


def test_plasma_palette_and_editor_background_survive_restart(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify plasma palette and editor background survive restart.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.app import Application
	from tyx.settings.preferences import Preferences
	config=tmp_path/'desktop';config.mkdir();settings=tmp_path/'app'
	monkeypatch.setenv('XDG_CONFIG_HOME',str(config));monkeypatch.setenv('TYX_CONFIG_DIR',str(settings))
	(config/'kdeglobals').write_text('[Colors:Window]\nBackgroundNormal=24,25,26\nForegroundNormal=230,231,232\n')
	prefs=Preferences();prefs.save(theme=PLASMA,editor_background='#f1e5c9')
	for _ in range(2):
		window=Application()
		try:
			assert window.style.theme_use()==PLASMA
			assert window.style.lookup('TFrame','background')=='#18191a'
			assert window.style.lookup('TCheckbutton','background',('active',))=='#18191a'
			window.update()
			assert window.cget('background')=='#18191a'
			assert window.editor.cget('background')=='#f1e5c9'
		finally:window.destroy()
