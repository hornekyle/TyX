"""Classic theme registration, assets, scaling and preference integration."""
from __future__ import annotations
import gc
from tkinter import ttk,font
from typing import TYPE_CHECKING
import pytest
from tests.ui.test_gui import app,pytestmark
from tyx.settings.preferences import Preferences
from tyx.ui.themes import plastik,qnx
from tyx.ui.themes.classic import button,indicator,tab

if TYPE_CHECKING:
	from tyx.ui.app import Application


@pytest.mark.parametrize('name',['Plastik','QNX'])
def test_classic_theme_registration_and_states(app: Application,name: str) -> None:
	"""Verify classic theme registration and states.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	name : str
		Name of the requested item, field or resource.
	"""
	module=plastik if name=='Plastik' else qnx;register=module.register_plastik_theme if name=='Plastik' else module.register_qnx_theme
	before=app.style.theme_use();images=app.classic_theme_images[name]
	assert register(app.style)==name and app.style.theme_use()==before
	assert app.classic_theme_images[name] is images and name in app.detect_themes()
	app.style.theme_use(name);app.deiconify();app.update()
	assert app.style.lookup('TFrame','background')==module.PALETTE.panel
	assert app.style.lookup('TEntry','fieldbackground')==module.PALETTE.field
	for style,element in (('TButton','button'),('TCombobox','combo.downarrow'),('TSpinbox','spin.uparrow'),('TCheckbutton','check'),('TRadiobutton','radio'),('TNotebook.Tab','tab')):
		assert name+'.'+element in str(app.style.layout(style))
	assert button(module.PALETTE).tobytes()!=button(module.PALETTE,state='pressed').tobytes()
	assert indicator(module.PALETTE).tobytes()!=indicator(module.PALETTE,selected=True).tobytes()
	assert tab(module.PALETTE).tobytes()!=tab(module.PALETTE,selected=True).tobytes()
	gc.collect()
	assert all(int(app.tk.call('image','width',str(photo)))>0 for photo in images.values())
	app.preferences.save(theme=name);assert Preferences(app.preferences.path).theme==name


@pytest.mark.parametrize('name',['Plastik','QNX'])
def test_classic_themes_fit_large_controls_and_preserve_editor_colors(app: Application,name: str) -> None:
	"""Verify classic themes fit large controls and preserve editor colors.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	name : str
		Name of the requested item, field or resource.
	"""
	app.style.theme_use(name);app.deiconify();large=font.Font(root=app,family='sans',size=20)
	app.style.configure('Large.TButton',font=large)
	frame=ttk.Frame(app);frame.pack()
	button=ttk.Button(frame,text='Apply document settings',style='Large.TButton');button.pack()
	combo=ttk.Combobox(frame,font=large,values=('One','Two'),state='readonly');combo.pack();combo.set('One')
	check=ttk.Checkbutton(frame,text='Selected');check.pack();check.state(['selected'])
	radio=ttk.Radiobutton(frame,text='Option');radio.pack();radio.state(['selected'])
	book=ttk.Notebook(frame);book.pack();book.add(ttk.Frame(book),text='First');book.add(ttk.Frame(book),text='Second')
	background=app.editor.cget('background');source=app.document.text
	app.update()
	assert button.winfo_width()>=large.measure('Apply document settings')+12
	assert button.winfo_height()>=large.metrics('linespace')+6
	assert combo.winfo_height()>=large.metrics('linespace')+4
	for theme in ('TyX',name,'BeOS',name):app.style.theme_use(theme);app.update()
	assert app.editor.cget('background')==background and app.document.text==source
	combo.state(['disabled']);app.update();combo.state(['!disabled'])
	frame.destroy()
