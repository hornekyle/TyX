"""Verify theme-aware surfaces without changing editor colors.

Classic Tk surfaces and build output track themes without changing editor
colors.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application


from tkinter import ttk,font
from tests.ui.test_gui import app,pytestmark
from tyx.ui.dialogs.prompts import ModalDialog
from tyx.ui.themes.irixium import PANEL, FIELD, TAB_BORDER, tab


def test_irixium_panels_dialogs_and_build_fields_follow_theme(app: Application) -> None:
	"""Verify irixium panels dialogs and build fields follow theme.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.style.theme_use('Irixium');app.update()
	assert app.cget('background')==PANEL
	assert all(panel.cget('background')==PANEL for panel in app.dock_host.panels.values())
	modal=ModalDialog(app,'Theme check');modal.deiconify();app.update()
	preferences=app.show_preferences();preferences.deiconify();app.update()
	assert modal.cget('background')==preferences.cget('background')==PANEL
	assert app.build_panel.text.cget('background')==FIELD
	assert app.editor.cget('background')==app.preferences.editor_colors['background']!=FIELD
	preferences.destroy();modal.cancel()
	app.build_panel.dock('floating',persist=False);app.update()
	assert app.build_panel.cget('background')==PANEL
	assert app.build_panel.text.cget('background')==FIELD
	app.build_panel.dock('bottom',persist=False)


def test_build_output_tracks_theme_changes_but_ignores_document_palette(app: Application) -> None:
	"""Verify build output tracks theme changes but ignores document palette.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.build_panel.dock('bottom',persist=False)
	app.build_panel.set_output('Build output stays intact\n')
	for theme in ('Irixium','BeOS','clam','Irixium'):
		app.style.theme_use(theme);app.update()
		expected=app.style.lookup('TEntry','fieldbackground') or '#ffffff'
		assert app.build_panel.text.cget('background')==expected
		app.apply_editor_colors({**app.editor_colors,'background':'#112233','foreground':'#abcdef','selection_background':'#876543'})
		app.update()
		assert app.build_panel.text.cget('background')==expected
		assert app.build_panel.text.cget('foreground')==(app.style.lookup('TEntry','foreground') or '#000000')
		assert app.build_panel.text.get('1.0','end-1c')=='Build output stays intact\n'
	assert app.editor.cget('background')=='#112233'
	# No perpetual idle refresh or configuration loop after a theme change.
	app.update();assert app.theme_surfaces.timer is None


def test_tall_irixium_tabs_have_fixed_cap_and_uniform_vertical_tiling_band(app: Application) -> None:
	"""Verify tall irixium tabs have fixed cap and uniform vertical tiling band.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.style.theme_use('Irixium');app.deiconify()
	large=font.Font(root=app,family='sans',size=34)
	app.style.configure('Tall.TNotebook.Tab',font=large,padding=(8,4))
	book=ttk.Notebook(app,style='Tall.TNotebook');book.pack()
	book.add(ttk.Frame(book),text='Tall tab\nSecond line')
	book.add(ttk.Frame(book),text='Another tab')
	app.update()
	image=tab();assert image.height-TAB_BORDER[1]-TAB_BORDER[3]==1
	for name in ('tab','tab0','tab1','tab2'):
		photo=app.irixium_theme_images[name]
		assert photo.height()==13
		# Every stretched side below the cap is vertical, never diagonal.
		for x in (0,1,2,28,29,30):
			assert app.tk.call(str(photo),'get',x,9)==app.tk.call(str(photo),'get',x,10)
	assert book.winfo_reqheight()>=large.metrics('linespace')*2
	book.select(1);app.update();book.destroy()
