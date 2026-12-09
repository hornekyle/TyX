"""Category migration and selective saves preserve complete settings."""
from __future__ import annotations
from pathlib import Path
import json
import pytest
from tyx.settings.preferences import Preferences
from tyx.settings.configuration_files import configuration_files
from tyx.settings import configuration_files as storage
from tyx.settings.transfer import export_settings, import_settings


def files(prefs: Preferences) -> dict[str,Path]:
	"""Return the files for the configuration files.

	Parameters
	----------
	prefs : Preferences
		Test case prefs supplied to this regression check.

	Returns
	-------
	dict[str, Path]
		The files for the configuration files.
	"""
	return {item.category:item.path for item in prefs.configuration_files()}


def test_legacy_migrates_every_field_without_writing_on_open(tmp_path: Path) -> None:
	"""Verify legacy migrates every field without writing on open.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	path.write_text(json.dumps(dict(theme='clam',editor_background='#aabbcc',inline_commands=['note'],build_command='make',tab_width=4,shortcuts={'save':'<F6>'},spell_language='en_US',default_zoom=130)))
	prefs=Preferences(path);before=prefs.snapshot()
	assert list(tmp_path.iterdir())==[path]
	prefs.save()
	assert Preferences(path).snapshot()==before
	inventory=files(prefs)
	assert len(inventory)==9 and set(json.loads(path.read_text()))=={'theme','toolbar_display','toolbar_visible'}
	all_keys=[key for item in configuration_files(path) for key in json.loads(item.path.read_text())]
	assert len(all_keys)==len(set(all_keys))
	assert set(before.to_flat())<=set(all_keys)
	assert json.loads(inventory['Colors'].read_text())['editor_colors']['background']=='#aabbcc'
	assert json.loads(inventory['Inline commands'].read_text())=={'inline_commands':['note']}
	assert json.loads(inventory['Editing'].read_text())['tab_width']==2


def test_only_changed_categories_are_replaced_and_suspension_covers_all(tmp_path: Path) -> None:
	"""Verify only changed categories are replaced and suspension covers all.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'preferences.json');prefs.save()
	before={item.path:(item.path.read_bytes(),item.path.stat().st_mtime_ns,item.path.stat().st_ino) for item in prefs.configuration_files()}
	prefs.save(default_zoom=140)
	for category,path in files(prefs).items():
		state=(path.read_bytes(),path.stat().st_mtime_ns,path.stat().st_ino)
		assert (state!=before[path])==(category=='Workspace and history')
	unchanged={path:path.read_bytes() for path in before}
	prefs.store.suspended=True;prefs.save(inline_commands=['note'])
	assert unchanged=={path:path.read_bytes() for path in before}


def test_categories_override_legacy_only_with_their_own_keys(tmp_path: Path) -> None:
	"""Verify categories override legacy only with their own keys.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';path.write_text(json.dumps(dict(inline_commands=['old'],theme='clam',editor_background='#123456')))
	(tmp_path/'inline-commands.json').write_text(json.dumps(dict(inline_commands=['new'],theme='wrong')))
	prefs=Preferences(path)
	assert prefs.inline_commands==('new',) and prefs.theme=='clam' and prefs.editor_background=='#123456'
	(tmp_path/'inline-commands.json').write_text('broken')
	assert Preferences(path).inline_commands==('old',)


@pytest.mark.parametrize('existing',[False,True])
def test_save_failure_restores_all_files_and_memory(tmp_path: Path,monkeypatch: pytest.MonkeyPatch,existing: bool) -> None:
	"""Verify save failure restores all files and memory.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	existing : bool
		Whether to enable existing for this operation.
	"""
	prefs=Preferences(tmp_path/'preferences.json')
	if existing:prefs.save()
	before={item.path:item.path.read_bytes() for item in prefs.configuration_files() if item.path.exists()}
	snapshot=prefs.snapshot();replace=storage.os.replace;count=0
	def fail(source: object,destination: object) -> None:
		"""Raise the failure required by this regression case.

		Parameters
		----------
		source : object
			Source text or source resource consumed by the operation.
		destination : object
			Test case destination supplied to this regression check.
		"""
		nonlocal count
		count+=1
		if count==2:raise OSError('Simulated replacement failure')
		replace(source,destination)
	monkeypatch.setattr(storage.os,'replace',fail)
	with pytest.raises(OSError,match='Simulated'):
		prefs.save(theme='clam',inline_commands=['new'],editor_background='#123456',default_zoom=140)
	assert prefs.snapshot()==snapshot
	assert before=={item.path:item.path.read_bytes() for item in prefs.configuration_files() if item.path.exists()}
	assert not list(tmp_path.glob('.tyx-settings-*'))


def test_complete_export_import_roundtrips_split_files(tmp_path: Path) -> None:
	"""Verify complete export import roundtrips split files.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	one=Preferences(tmp_path/'one/preferences.json');one.save(inline_commands=['note'],editor_background='#123456',build_command='make',default_zoom=150)
	export=tmp_path/'backup.zip';export_settings(export,one.snapshot())
	two=Preferences(tmp_path/'two/preferences.json');two.apply(import_settings(export,two.snapshot()))
	assert Preferences(two.path).snapshot()==one.snapshot()


def test_defaults_need_no_file_access_and_reset_every_category(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify defaults need no file access and reset every category.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	prefs=Preferences(tmp_path/'preferences.json')
	prefs.save(theme='clam',mode='text',inline_commands=['note'],editor_background='#123456',default_zoom=150,spell_enabled=False,build_configurations={'Custom':dict(build_command='make')},active_build_configuration='Custom',recent_files=[str(tmp_path/'document.typ')])
	with monkeypatch.context() as isolated:
		isolated.setattr(storage.ConfigurationStore,'read',lambda self:pytest.fail('Defaults must not read stored settings'))
		defaults=Preferences.defaults()
	assert defaults.build.build_configurations=={} and defaults.build.active_build_configuration==''
	assert defaults.editing.inline_commands==() and defaults.workspace.recent_files==[]
	prefs.apply(defaults)
	assert Preferences(prefs.path).snapshot()==defaults
	prefs.save(mode='both')
	assert Preferences(prefs.path).build_configurations=={}
	assert json.loads((tmp_path/'build.json').read_text())['build_configurations']=={}
	assert json.loads((tmp_path/'inline-commands.json').read_text())['inline_commands']==[]
