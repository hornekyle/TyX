"""Confirmed configuration reset applies defaults and clears named lists."""
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING
from tests.ui.test_gui import app,pytestmark,set_document
from tyx.ui.dialogs.preferences import PreferencesDialog
from tyx.settings.preferences import Preferences
from tyx.settings.build_configurations import BUILD_DEFAULTS

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


def customize(dialog: PreferencesDialog) -> None:
	"""Return the customize for the settings reset GUI.

	Parameters
	----------
	dialog : PreferencesDialog
		Test case dialog supplied to this regression check.
	"""
	before=dialog.app.preferences.snapshot()
	custom=replace(before,appearance=replace(before.appearance,theme='clam',toolbar_display='text',editor_background='#123456',editor_colors=dict(before.appearance.editor_colors,background='#123456')),
		editing=replace(before.editing,inline_commands=('note',),tab_width=4),
		build=replace(before.build,build_configurations={'Custom':dict(BUILD_DEFAULTS,build_command='make',render_threads=2)},active_build_configuration='Custom',build_command='make',render_threads=2),
		workspace=replace(before.workspace,default_zoom=150,recent_files=['/tmp/paper.typ'],toolbars_locked=True),spelling=replace(before.spelling,spell_enabled=False))
	dialog.transfer.stage(custom);assert dialog.apply(),dialog.error.cget('text')


def test_declining_reset_changes_no_saved_or_pending_settings(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify declining reset changes no saved or pending settings.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog=PreferencesDialog(app,page='Configuration Files');customize(dialog)
	dialog.background.set('#abcdef');dialog.commands.insert('end','\nunsaved')
	before=app.preferences.snapshot();draft=dialog.commands.get('1.0','end-1c')
	files={item.path:item.path.read_bytes() for item in app.preferences.configuration_files()};prompts=[]
	def decline(title: str,text: str,**kwargs: object) -> bool:
		"""Return the decline for the settings reset GUI.

		Parameters
		----------
		title : str
			Title shown for the dialog, document or navigation item.
		text : str
			Text to inspect, display or transform.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		bool
			The decline for the settings reset GUI.
		"""
		prompts.append((title,text,kwargs));return False
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.messagebox.askyesno',decline)
	dialog.transfer.reset_settings()
	assert prompts and prompts[0][2]['default']=='no' and 'Are you sure' in prompts[0][1]
	assert app.preferences.snapshot()==before and dialog.background.get()=='#abcdef' and dialog.commands.get('1.0','end-1c')==draft
	assert all(path.read_bytes()==raw for path,raw in files.items());dialog.destroy()


def test_confirmed_reset_persists_defaults_and_keeps_documents(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify confirmed reset persists defaults and keeps documents.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();set_document(app,'= Keep document\nText and $x$.')
	dialog=PreferencesDialog(app,page='Configuration Files');customize(dialog)
	document=app.document;source=document.text;tabs=tuple(app.tabs)
	monkeypatch.setattr('tyx.ui.dialogs.settings_transfer.messagebox.askyesno',lambda *args,**kwargs:True)
	dialog.transfer.reset_settings()
	defaults=Preferences.defaults()
	assert app.preferences.snapshot()==defaults,dialog.error.cget('text')
	assert Preferences(app.preferences.path).snapshot()==defaults
	assert app.inline_commands==() and app.preferences.build_configurations=={}
	assert dialog.build_profiles.tree.get_children()==() and app.builds.configuration.get()==''
	assert app.builds.selector.instate(['disabled'])
	assert app.preferences.recent_files==[] and not app.toolbar_dock.locked.get()
	assert app.style.theme_use()=='TyX' and app.editor_colors==defaults.appearance.editor_colors
	assert tuple(app.tabs)==tabs and app.document is document and document.text==source
	page=dialog.pages['Configuration Files'];buttons={str(widget.cget('text')):widget for widget in page.winfo_children() if 'text' in widget.keys()}
	assert buttons['Export settings…'].grid_info()['row']==buttons['Reset all settings…'].grid_info()['row']==0
	# Later preference saves must not recreate a named Default configuration.
	dialog.destroy();app.preferences.save();assert Preferences(app.preferences.path).build_configurations=={}


def test_create_and_delete_first_build_configuration_after_reset(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify create and delete first build configuration after reset.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	dialog=PreferencesDialog(app,page='Build');editor=dialog.build_profiles
	assert not editor.profiles
	monkeypatch.setattr('tyx.ui.dialogs.build_profiles.simpledialog.askstring',lambda *args,**kwargs:'First')
	editor.new();assert editor.current=='First' and editor.tree.get_children()==('First',)
	dialog.command.set('echo first');assert dialog.apply()
	assert app.builds.selector.get()=='First' and not app.builds.selector.instate(['disabled'])
	editor.delete();assert not editor.profiles and editor.tree.get_children()==()
	assert dialog.apply() and app.preferences.build_configurations=={}
	dialog.destroy()
