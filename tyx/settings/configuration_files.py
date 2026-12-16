"""Categorized settings files with legacy loading and selective atomic saves."""
from __future__ import annotations
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
import json
import os
import tempfile
from tyx.settings.store import SettingsStore


@dataclass(frozen=True)
class ConfigurationFile:
	category: str
	path: Path
	keys: tuple[str,...]


def configuration_files(primary: Path) -> tuple[ConfigurationFile,...]:
	"""Describe the nine configuration files and their owned setting keys.

	Parameters
	----------
	primary : Path
		Primary used by this operation.

	Returns
	-------
	tuple[ConfigurationFile, ...]
		Ordered file descriptions, each with a category, path and owned
		keys.
	"""
	groups=(
		('Appearance',primary.name,('theme','toolbar_display','toolbar_visible')),
		('Colors','editor-colors.json',('editor_background','editor_colors','comparison_colors_version')),
		('Fonts','fonts.json',('editor_fonts',)),
		('Editing','editing.json',('tab_width','tab_width_unit','bracket_pairs','bracket_defaults_version')),
		('Inline commands','inline-commands.json',('inline_commands',)),
		('Keyboard shortcuts','shortcuts.json',('shortcuts','shortcut_defaults_version','panel_shortcut_defaults_version')),
		('Build and rendering','build.json',('build_command','build_directory','preview_root','render_figures','render_inline_commands','render_threads','build_method','build_configurations','active_build_configuration','archive_typst_arguments')),
		('Workspace and history','workspace.json',('default_zoom','docks','dock_edges','dock_sizes','dock_geometry','recent_file_limit','recent_files','toolbar_layout','toolbars_locked','view_layout','dock_order')),
		('Spelling','spelling.json',('spell_enabled','spell_language')),
	)
	return tuple(ConfigurationFile(category,primary.parent/name,keys) for category,name,keys in groups)


def stage_file(path: Path, data: bytes) -> Path:
	"""Write configuration bytes to a private sibling staging file.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	data : bytes
		Input payload to inspect or transform.

	Returns
	-------
	Path
		Path to the temporary file containing the staged configuration
		bytes.
	"""
	fd,name=tempfile.mkstemp(dir=path.parent,prefix='.tyx-settings-')
	temporary=Path(name)
	try:
		with os.fdopen(fd,'wb') as stream:stream.write(data)
	except BaseException:
		temporary.unlink(missing_ok=True);raise
	return temporary


class ConfigurationStore(SettingsStore):
	def read(self) -> dict[str,object]:
		# The primary file may still be an old, combined preferences file. Category
		# files override only their own keys; opening the app performs no migration writes.
		"""Merge legacy preferences with their category-specific overrides.

		Returns
		-------
		dict[str, object]
			Combined preferences with category values overriding legacy keys.
		"""
		values=super().read()
		for item in configuration_files(self.path)[1:]:
			data=SettingsStore(item.path).read()
			values.update({key:data[key] for key in item.keys if key in data})
		return values

	def write(self, values: Mapping[str,object]) -> None:
		"""Save changed category files with staging and failure rollback.

		Parameters
		----------
		values : Mapping[str, object]
			Values supplied for validation, lookup or assignment.
		"""
		if self.suspended:return
		self.path.parent.mkdir(parents=True,exist_ok=True)
		staged: list[tuple[Path,Path,Path | None]]=[]
		committed: list[tuple[Path,Path | None]]=[]
		retained=set()
		try:
			for item in configuration_files(self.path):
				payload={key:values[key] for key in item.keys if key in values}
				data=(json.dumps(payload,indent=2)+'\n').encode('utf-8')
				try:before=item.path.read_bytes()
				except FileNotFoundError:before=None
				if before==data:continue
				new=stage_file(item.path,data)
				staged.append((item.path,new,None))
				backup=stage_file(item.path,before) if before is not None else None
				staged[-1]=(item.path,new,backup)
			# Category files must all exist before the old combined file loses keys.
			for path,new,backup in reversed(staged):
				os.replace(new,path);committed.append((path,backup))
		except OSError as error:
			failures=[]
			for path,backup in reversed(committed):
				try:
					if backup is None:path.unlink(missing_ok=True)
					else:os.replace(backup,path)
				except OSError as failure:
					if backup is not None:retained.add(backup)
					failures.append(f'{path}: {failure}; recovery copy: {backup}')
			if failures:raise OSError(str(error)+'; could not restore '+ '; '.join(failures)) from error
			raise
		finally:
			for _,new,backup in staged:
				new.unlink(missing_ok=True)
				if backup is not None and backup not in retained:backup.unlink(missing_ok=True)
