"""Stage portable settings in Preferences without changing them on import."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
from typing import TYPE_CHECKING
from tyx.ui.icons import IconButton
from tyx.ui.dialogs import files
from tyx.ui.dialogs.prompts import messagebox
from tyx.settings.preferences import Preferences
from tyx.settings import transfer
from tyx.ui.dialogs.settings_categories import choose_categories

if TYPE_CHECKING:
	from tyx.ui.dialogs.preferences import PreferencesDialog
	from tyx.settings.schema import SettingsSnapshot


class SettingsTransfer:
	def __init__(self, dialog: PreferencesDialog) -> None:
		"""Initialize the settings transfer.

		Parameters
		----------
		dialog : PreferencesDialog
			Dialog used by this operation.
		"""
		self.dialog=dialog;self.workspace=None
		row=dialog.pages['Configuration Files']
		IconButton(row,text='Export settings…',icon_action='save',command=self.export_settings).grid(row=0,column=0,sticky='w',padx=(0,6))
		IconButton(row,text='Import settings…',icon_action='open',command=self.import_settings).grid(row=0,column=1,sticky='w',padx=(0,6))
		IconButton(row,text='Reset all settings…',icon_action='reset',command=self.reset_settings).grid(row=0,column=2,sticky='w')
		from tyx.ui.dialogs.configuration_files import ConfigurationFiles
		self.configuration_files=ConfigurationFiles(row,dialog.app.preferences)
		colors=dialog.color_controls
		IconButton(colors,text='Export color scheme…',icon_action='save',command=self.export_colors).grid(row=2,column=0,sticky='ew',padx=(0,6),pady=(10,0))
		IconButton(colors,text='Import color scheme…',icon_action='open',command=self.import_colors).grid(row=2,column=1,sticky='ew',pady=(10,0))

	def reset_settings(self) -> None:
		"""Confirm and immediately apply the initial configuration defaults."""
		dialog=self.dialog;app=dialog.app
		if app.inline_commands and any(view.draft is not None for tab in app.tabs for view in tab.views):
			dialog.error.configure(text='Apply or cancel inline component edits before resetting settings.');return
		if not messagebox.askyesno('Reset all TyX settings',
			'Are you sure you want to reset all configuration files to their initial defaults?\n\n'
			'This immediately replaces saved settings and pending preferences, clears all named build configurations and inline commands, '
			'and clears recent-file history. Open documents stay open. This cannot be undone; export a settings backup first if needed.',
			parent=dialog,default='no'):return
		self.stage(Preferences.defaults())
		if dialog.apply():
			self.configuration_files.refresh()
			app.status.set('All TyX configuration files reset to defaults.')

	def choose(self, *, save: bool, colors: bool=False) -> Path | None:
		"""Choose the settings transfer.

		Parameters
		----------
		save : bool
			Whether the file picker selects an export destination.
		colors : bool, optional
			Editor palette mapping display roles to color values.

		Returns
		-------
		Path | None
			Resolved filesystem location produced by the operation.
		"""
		options=dict(parent=self.dialog,title=('Export ' if save else 'Import ')+('editor color scheme' if colors else 'TyX settings'),filetypes=[('JSON files','*.json'),('All files','*')] if colors else [('ZIP archives','*.zip'),('All files','*')])
		if save:options.update(initialfile='TyX-colors.json' if colors else 'TyX-settings.zip',defaultextension='.json' if colors else '.zip')
		value=(files.asksaveasfilename if save else files.askopenfilename)(**options)
		if not value:return None
		path=Path(value)
		if save and path.resolve() in {item.path.resolve() for item in self.dialog.app.preferences.configuration_files()}:
			self.dialog.error.configure(text='Choose a separate export file; active configuration files use a different format.')
			return None
		return path

	def export_colors(self) -> None:
		"""Export the colors."""
		path=self.choose(save=True,colors=True)
		if path is None:return
		try:transfer.export_colors(path,{key:var.get() for key,var in self.dialog.color_vars.items()})
		except (OSError,ValueError) as error:self.dialog.error.configure(text=str(error));return
		self.dialog.error.configure(text=f'Exported color scheme to {path.name}.')

	def import_colors(self) -> None:
		"""Import the colors."""
		path=self.choose(save=False,colors=True)
		if path is None:return
		try:colors=transfer.import_colors(path)
		except (OSError,ValueError) as error:self.dialog.error.configure(text=str(error));return
		self.set_colors(colors)
		self.dialog.error.configure(text='Color scheme loaded. Choose Apply or OK to save it.')

	def set_colors(self, colors: dict[str,str]) -> None:
		"""Set the colors.

		Parameters
		----------
		colors : dict[str, str]
			Editor palette mapping display roles to color values.
		"""
		dialog=self.dialog;dialog.batching_colors=True
		try:
			for key,value in colors.items():dialog.color_vars[key].set(value)
		finally:dialog.batching_colors=False
		dialog.color_example.update_colors({key:var.get() for key,var in dialog.color_vars.items()})

	def export_settings(self) -> None:
		"""Export the settings."""
		selected=choose_categories(self.dialog,transfer.category_names())
		if selected is None:return
		path=self.choose(save=True)
		if path is None:return
		try:transfer.export_settings(path,self.dialog.app.preferences.snapshot(),selected)
		except (OSError,ValueError) as error:self.dialog.error.configure(text=str(error));return
		self.dialog.error.configure(text=f'Exported saved settings to {path.name}. Unsaved dialog edits are not included.')

	def import_settings(self) -> None:
		"""Import the settings."""
		path=self.choose(save=False)
		if path is None:return
		try:payloads=transfer.read_settings_archive(path)
		except (OSError,ValueError) as error:self.dialog.error.configure(text=str(error));return
		selected=choose_categories(self.dialog,payloads,importing=True)
		if selected is None:return
		try:snapshot=transfer.import_categories(payloads,self.dialog.app.preferences.snapshot(),selected)
		except (OSError,ValueError) as error:self.dialog.error.configure(text=str(error));return
		self.stage(snapshot,selected)
		self.dialog.error.configure(text='Settings loaded for review. Choose Apply or OK to save and activate them; Cancel leaves saved settings unchanged.')

	def stage(self, snapshot: SettingsSnapshot, categories: tuple[str,...] | None=None) -> None:
		"""Load selected settings groups into the pending preference controls.

		Parameters
		----------
		snapshot : SettingsSnapshot
			Captured immutable state to read, compare or restore.
		categories : tuple[str, ...] | None, optional
			Categories selected for export, import or display.
		"""
		selected=set(transfer.category_names() if categories is None else categories)
		dialog=self.dialog;appearance=snapshot.appearance;editing=snapshot.editing;workspace=snapshot.workspace
		if 'Appearance' in selected:
			for variable,value in ((dialog.theme,appearance.theme or 'TyX'),(dialog.toolbar,appearance.toolbar_display),(dialog.toolbar_visible,appearance.toolbar_visible)):variable.set(value)
		if 'Colors' in selected:self.set_colors(appearance.editor_colors)
		if 'Fonts' in selected:
			for role,values in appearance.editor_fonts.items():
				variables=dialog.font_vars[role]
				for key,value in (('family',values['family']),('size',values['size']),('bold',values['weight']=='bold'),('italic',values['slant']=='italic')):variables[key].set(value)
		if 'Editing' in selected:
			dialog.tab_width.set(editing.tab_width)
			dialog.bracket_pairs.delete('1.0','end');dialog.bracket_pairs.insert('1.0','\n'.join(editing.bracket_pairs))
		if 'Inline commands' in selected:
			dialog.commands.delete('1.0','end');dialog.commands.insert('1.0','\n'.join(editing.inline_commands))
		if 'Keyboard shortcuts' in selected:
			dialog.shortcut_values=dict(editing.shortcuts)
			for action,value in editing.shortcuts.items():dialog.shortcut_tree.set(action,'keys',value)
			dialog.filter_shortcuts()
		if 'Workspace and history' in selected:
			self.workspace=workspace;dialog.zoom.set(workspace.default_zoom);dialog.recent_file_limit.set(workspace.recent_file_limit)
			for name,position in workspace.docks.items():dialog.positions[name].set(position)
		if 'Spelling' in selected:
			dialog.spell_enabled.set(snapshot.spelling.spell_enabled);dialog.spell_language.set(snapshot.spelling.spell_language)
		if 'Build and rendering' in selected:
			profiles=dialog.build_profiles;profiles.profiles=deepcopy(snapshot.build.build_configurations)
			profiles.current=snapshot.build.active_build_configuration;profiles.rebuild();profiles.load(profiles.current,fallback=snapshot.to_flat())

	def activate_workspace(self) -> None:
		"""Activate imported or reset panel and toolbar layout settings."""
		if self.workspace is None:return
		dialog=self.dialog;app=dialog.app;prefs=app.preferences;host=app.dock_host
		if host.save_timer is not None:app.after_cancel(host.save_timer);host.save_timer=None
		host.sizes=prefs.dock_sizes.copy()
		host.order=prefs.dock_order.copy()
		for edge,region in host.edges.items():region.configure(**({'width':host.sizes[edge]} if edge in ('left','right') else {'height':host.sizes[edge]}))
		for name,entry in host.entries().items():
			panel=host.panels.get(name)
			if panel is not None and panel.floating:panel.dock('hidden',persist=False)
			entry.last_edge=prefs.dock_edges[name]
			if panel is not None:panel.saved_floating_geometry=prefs.dock_geometry.get(name)
			if prefs.docks[name]!='view':host.set_position(name,prefs.docks[name],persist=False)
		app.workspace.restore_panel_layout(prefs.view_layout)
		host.refresh_edges()
		dock=app.toolbar_dock
		if dock.timer is not None:app.after_cancel(dock.timer);dock.timer=None
		dock.positions=deepcopy(prefs.toolbar_layout);dock.locked.set(prefs.toolbars_locked);dock.layout()
		app.setup_menu();self.workspace=None
