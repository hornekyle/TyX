"""Settings imports stage changes and preserve complete workspace preferences."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING
from tests.ui.test_gui import app,pytestmark,wait_for
from tyx.ui.dialogs.preferences import PreferencesDialog
from tyx.settings.transfer import export_settings,export_colors
from tyx.settings.toolbars import toolbar_layout
from tyx.settings.preferences import Preferences
from tyx.settings.schema import BuildSettings
from tyx.settings.build_configurations import BUILD_DEFAULTS

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


def test_import_color_preview_cancel_and_apply(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify import color preview cancel and apply.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	before=app.preferences.editor_colors.copy();path=tmp_path/'colors.json'
	export_colors(path,dict(before,background='#123456'))
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.askopenfilename',lambda **kwargs:str(path))
	dialog=PreferencesDialog(app);dialog.transfer.import_colors()
	assert dialog.background.get()=='#123456' and app.editor_colors==before
	dialog.destroy();assert app.preferences.editor_colors==before
	dialog=PreferencesDialog(app);dialog.transfer.import_colors();assert dialog.apply()
	assert app.preferences.editor_colors['background']=='#123456';dialog.destroy()


def test_all_settings_staged_then_apply_workspace_and_profiles(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify all settings staged then apply workspace and profiles.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.update();before=app.preferences.snapshot()
	workspace=replace(before.workspace,default_zoom=140,dock_sizes=dict(before.workspace.dock_sizes,left=310),toolbars_locked=True,toolbar_layout=toolbar_layout({'main':dict(edge='bottom',row=1,order=0),'tabs':dict(edge='top',row=0,order=0)}))
	appearance=replace(before.appearance,theme=app.style.theme_use(),toolbar_display='text')
	profile=dict(BUILD_DEFAULTS,build_command='echo imported configuration',build_method='typst')
	build=BuildSettings(**profile,build_configurations={'Imported':profile},active_build_configuration='Imported')
	imported=replace(before,workspace=workspace,appearance=appearance,build=build)
	path=tmp_path/'all.zip';export_settings(path,imported)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.askopenfilename',lambda **kwargs:str(path))
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.choose_categories',lambda parent,categories,**kwargs:tuple(categories))
	dialog=PreferencesDialog(app);dialog.transfer.import_settings()
	assert app.preferences.snapshot()==before and dialog.zoom.get()=='140'
	dialog.destroy();assert app.preferences.snapshot()==before
	dialog=PreferencesDialog(app);dialog.transfer.import_settings();assert dialog.apply(),dialog.error.cget('text')
	assert app.preferences.default_zoom==140 and app.preferences.toolbars_locked
	assert app.toolbar_dock.positions['main']['edge']=='bottom' and app.toolbar_dock.locked.get()
	assert app.preferences.dock_sizes['left']==310 and app.preferences.active_build_configuration=='Imported'
	dialog.destroy();app.update()
	restored=Preferences(app.preferences.path)
	assert restored.active_build_configuration=='Imported' and restored.build_command=='echo imported configuration'
	assert restored.toolbar_layout['main']['edge']=='bottom' and restored.toolbars_locked


def test_invalid_import_changes_nothing(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify invalid import changes nothing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'bad.json';path.write_text('{not json')
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.askopenfilename',lambda **kwargs:str(path))
	dialog=PreferencesDialog(app);before=app.preferences.snapshot();colors={key:var.get() for key,var in dialog.color_vars.items()}
	dialog.transfer.import_settings();assert dialog.error.cget('text')
	assert app.preferences.snapshot()==before and colors=={key:var.get() for key,var in dialog.color_vars.items()}
	dialog.destroy()


def test_configuration_inventory_and_read_only_saved_file_view(app: Application) -> None:
	"""Verify configuration inventory and read only saved file view.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.preferences.save(inline_commands=['note'])
	dialog=PreferencesDialog(app,page='Configuration Files');app.update()
	page=dialog.pages['Configuration Files'];viewer=dialog.transfer.configuration_files
	assert not any(widget.winfo_class()=='TLabelframe' for widget in page.winfo_children())
	buttons={str(widget.cget('text')):widget for widget in page.winfo_children() if 'text' in widget.keys()}
	assert 'Export settings…' in buttons and 'Import settings…' in buttons
	assert len(viewer.tree.get_children())==len(app.preferences.configuration_files())==9
	for item in app.preferences.configuration_files():
		assert viewer.tree.set(item.category,'location')==str(item.path.absolute())
	viewer.tree.selection_set('Inline commands');app.update()
	assert '"note"' in viewer.text.get('1.0','end-1c') and str(viewer.text.cget('state'))=='disabled'
	before=viewer.text.get('1.0','end-1c');viewer.text.insert('1.0','No edit')
	assert viewer.text.get('1.0','end-1c')==before
	dialog.commands.delete('1.0','end');dialog.commands.insert('1.0','warning')
	assert '"warning"' not in viewer.text.get('1.0','end-1c')
	assert dialog.apply();app.update()
	assert '"warning"' in viewer.text.get('1.0','end-1c')
	dialog.destroy()


def test_export_cannot_overwrite_any_active_configuration_file(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify export cannot overwrite any active configuration file.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.preferences.save();dialog=PreferencesDialog(app)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.choose_categories',lambda parent,categories,**kwargs:tuple(categories))
	for item in app.preferences.configuration_files():
		before=item.path.read_bytes()
		monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.asksaveasfilename',lambda **kwargs:str(item.path))
		dialog.transfer.export_settings();dialog.transfer.export_colors()
		assert item.path.read_bytes()==before and 'separate export file' in dialog.error.cget('text')
	dialog.destroy()


def test_export_category_review_precedes_zip_destination_and_cancel_aborts(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify export category review precedes zip destination and cancel aborts.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.settings import transfer
	dialog=PreferencesDialog(app);calls=[];path=tmp_path/'selected.zip'
	def select(parent: object,categories: object,**kwargs: object) -> tuple[str,...]:
		"""Select the settings transfer GUI.

		Parameters
		----------
		parent : object
			Parent widget or controller that owns the created resource.
		categories : object
			Categories selected for export, import or display.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		tuple[str, ...]
			Fixture or simulated result consumed by the test.
		"""
		calls.append('categories');assert tuple(categories)==transfer.category_names();return ('Colors','Inline commands')
	def save(**kwargs: object) -> str:
		"""Save the settings transfer GUI.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		str
			Fixture or simulated result consumed by the test.
		"""
		calls.append('destination');assert kwargs['defaultextension']=='.zip';return str(path)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.choose_categories',select)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.asksaveasfilename',save)
	dialog.transfer.export_settings()
	assert calls==['categories','destination'] and tuple(transfer.read_settings_archive(path))==('Colors','Inline commands')
	calls.clear();monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.choose_categories',lambda *args,**kwargs:None)
	dialog.transfer.export_settings();assert not calls
	dialog.destroy()


def test_import_category_cancel_preserves_saved_and_pending_settings(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify import category cancel preserves saved and pending settings.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.preferences.save();before=app.preferences.snapshot()
	contents={item.path:item.path.read_bytes() for item in app.preferences.configuration_files()}
	path=tmp_path/'import.zip';export_settings(path,replace(before,workspace=replace(before.workspace,default_zoom=150)))
	dialog=PreferencesDialog(app);dialog.zoom.set(180);dialog.commands.insert('1.0','draft')
	order=[]
	def open_file(**kwargs: object) -> str:
		"""Open the file.

		Parameters
		----------
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		str
			Fixture or simulated result consumed by the test.
		"""
		order.append('file');return str(path)
	def cancel_categories(parent: object,categories: object,**kwargs: object) -> None:
		"""Cancel the categories.

		Parameters
		----------
		parent : object
			Parent widget or controller that owns the created resource.
		categories : object
			Categories selected for export, import or display.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		order.append('categories');assert kwargs['importing'];return None
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.askopenfilename',open_file)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.choose_categories',cancel_categories)
	dialog.transfer.import_settings()
	assert order==['file','categories'] and dialog.zoom.get()=='180' and dialog.commands.get('1.0','end-1c')=='draft'
	assert app.preferences.snapshot()==before and dialog.transfer.workspace is None
	assert all(path.read_bytes()==raw for path,raw in contents.items())
	dialog.destroy()


def test_partial_import_leaves_unselected_dialog_edits_untouched(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify partial import leaves unselected dialog edits untouched.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	before=app.preferences.snapshot();colors=dict(before.appearance.editor_colors,background='#123456')
	imported=replace(before,appearance=replace(before.appearance,editor_background='#123456',editor_colors=colors),editing=replace(before.editing,inline_commands=('note',)))
	path=tmp_path/'selected.zip';export_settings(path,imported)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.files.askopenfilename',lambda **kwargs:str(path))
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.choose_categories',lambda *args,**kwargs:('Colors','Inline commands'))
	dialog=PreferencesDialog(app);dialog.zoom.set(180);dialog.tab_width.set(3)
	dialog.transfer.import_settings()
	assert dialog.zoom.get()=='180' and dialog.tab_width.get()=='3' and dialog.transfer.workspace is None
	assert dialog.background.get()=='#123456' and dialog.commands.get('1.0','end-1c')=='note'
	assert app.preferences.snapshot()==before
	assert dialog.apply()
	assert app.preferences.default_zoom==180 and app.preferences.tab_width==3
	assert app.preferences.inline_commands==('note',) and app.preferences.editor_background=='#123456'
	dialog.destroy()
