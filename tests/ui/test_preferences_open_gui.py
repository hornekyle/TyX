"""Opening preferences must not activate themes or sweep unrelated widgets."""
from __future__ import annotations
from typing import TYPE_CHECKING
from tests.ui.test_gui import app,pytestmark,wait_for
from tyx.ui.dialogs.preferences import PreferencesDialog
from tyx.ui.dialogs.color_example import ColorExample

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


def test_open_does_not_load_theme_packages_or_restyle_app(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify open does not load theme packages or restyle app.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.update();before=app.style.theme_use();layout=[]
	package='ttk::theme::PreferenceTest'
	app.tk.call('package','ifneeded',package,'1.0','ttk::style theme create PreferenceTest; ttk::style theme use PreferenceTest; package provide '+package+' 1.0')
	monkeypatch.setattr(app.kde_theme,'refresh_geometry',lambda:layout.append(True))
	dialog=PreferencesDialog(app);app.update()
	assert app.style.theme_use()==before
	assert 'PreferenceTest' in app.detect_themes()
	assert 'PreferenceTest' not in app.style.theme_names()
	assert not layout
	dialog.destroy()
	assert app.style.theme_use()==before
	# Explicit selection still loads an installed theme and activates it on Apply.
	dialog=PreferencesDialog(app);dialog.theme.set('PreferenceTest')
	assert dialog.apply()
	assert app.style.theme_use()=='PreferenceTest'
	dialog.destroy()


def test_font_probes_wait_for_fonts_page_and_preview_initializes_once(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify font probes wait for fonts page and preview initializes once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.update();probes=[];updates=[]
	monkeypatch.setattr('tyx.ui.dialogs.preferences.monospaced',lambda root,family:probes.append(family) or True)
	original=ColorExample.update_colors
	def update(example: ColorExample, colors: dict[str,str]) -> None:
		"""Update the preferences open GUI.

		Parameters
		----------
		example : ColorExample
			Test case example supplied to this regression check.
		colors : dict[str, str]
			Editor palette mapping display roles to color values.
		"""
		updates.append(True);original(example,colors)
	monkeypatch.setattr(ColorExample,'update_colors',update)
	dialog=PreferencesDialog(app);app.update()
	assert not probes and len(updates)==1
	assert dialog.color_example not in app.previews.auxiliary_requests
	assert dialog.color_example.timer is None
	dialog.notebook.select(dialog.pages['Fonts'])
	wait_for(app,lambda:bool(probes) and dialog.font_timer is None)
	assert 'mono' in dialog.raw_font_combo.cget('values')
	dialog.destroy()


def test_description_spans_both_archive_control_columns(app: Application) -> None:
	"""Verify description spans both archive control columns.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.show_panel('archive');app.update()
	panel=app.dock_host.panels['archive']
	assert panel.message.master is panel.member_tools
	assert int(panel.message.grid_info()['columnspan'])==2
	assert abs(int(panel.message.cget('wraplength'))-(panel.message.winfo_width()-4))<=1


def test_failed_theme_loader_leaves_current_theme_and_settings_intact(app: Application) -> None:
	"""Verify failed theme loader leaves current theme and settings intact.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.update();before=app.style.theme_use()
	package='ttk::theme::BrokenPreferenceTest'
	app.tk.call('package','ifneeded',package,'1.0','ttk::style theme use clam; error {Theme failed to load}')
	dialog=PreferencesDialog(app);dialog.theme.set('BrokenPreferenceTest')
	assert not dialog.apply()
	assert app.style.theme_use()==before
	assert app.preferences.theme!='BrokenPreferenceTest'
	dialog.destroy()
