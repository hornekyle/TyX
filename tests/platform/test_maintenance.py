"""Maintenance plans are read-only and remove only TyX-owned resources."""
from __future__ import annotations
from pathlib import Path
from types import SimpleNamespace
import json
import pytest
from tyx.platform import maintenance as maintenance, installation as inst, dependencies
from tests.platform.test_installation import user_environment,spy_archive
from tyx.settings.preferences import Preferences


def inventory(python: Path) -> dependencies.PythonReport:
	"""Return the inventory for the maintenance.

	Parameters
	----------
	python : Path
		Selected Python interpreter executable.

	Returns
	-------
	dependencies.PythonReport
		The inventory for the maintenance.
	"""
	return dependencies.PythonReport(python,'3.12',str(python),(dependencies.PackageStatus('typst','Missing/unavailable'),),('typst is missing; installation allowed',))


def test_review_has_no_writes_and_install_accepts_warnings(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify review has no writes and install accepts warnings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	home,_=user_environment(tmp_path,monkeypatch)
	monkeypatch.setattr(maintenance,'check_python',inventory);monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	plan=maintenance.review_install()
	assert not (home/'.local').exists()
	assert all(item.action in ('Create','Refresh') for item in plan.work)
	result=inst.install_application(spy_archive(tmp_path),plan=plan)
	assert result.paths.archive.exists() and result.notices
	assert maintenance.review_install().work[0].action=='Replace'


def test_uninstall_keeps_packages_documents_and_other_associations(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify uninstall keeps packages documents and other associations.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	home,_=user_environment(tmp_path,monkeypatch);source=spy_archive(tmp_path)
	monkeypatch.setattr(inst,'check_python',inventory);monkeypatch.setattr(inst,'refresh_desktop',lambda paths:())
	monkeypatch.setattr(maintenance,'refresh_desktop',lambda paths:())
	result=inst.install_application(source)
	document=home/'paper.typ';document.write_text('Keep document')
	package=home/'venv/package.py';package.parent.mkdir();package.write_text('Keep package')
	settings=home/'config/tyx/preferences.json';prefs=Preferences(settings);prefs.save(inline_commands=['note'])
	unrelated=settings.parent/'personal.json';unrelated.write_text('{}')
	shared=home/'config/mimeapps.list'
	shared.write_text('# Keep comment\n[Default Applications]\napplication/x-typesetter='+result.paths.desktop.name+';other.desktop;\ntext/plain=editor.desktop;\n')
	plan=maintenance.review_uninstall(settings=settings)
	assert settings.exists() and result.paths.archive.exists()
	removed=maintenance.uninstall_application(plan)
	assert result.paths.archive in removed.removed and settings in removed.removed
	assert not result.paths.desktop.exists() and not result.paths.icon.exists() and not result.paths.mime.exists()
	assert source.exists() and package.exists() and document.exists() and unrelated.exists()
	assert all(not item.path.exists() for item in prefs.configuration_files())
	assert '# Keep comment' in shared.read_text() and 'other.desktop;' in shared.read_text() and 'text/plain=editor.desktop;' in shared.read_text()
	assert result.paths.desktop.name not in shared.read_text()


def test_changed_target_requires_a_new_review(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify changed target requires a new review.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	user_environment(tmp_path,monkeypatch);monkeypatch.setattr(maintenance,'check_python',inventory)
	plan=maintenance.review_install();plan.paths.archive.parent.mkdir(parents=True);plan.paths.archive.write_bytes(b'Arrived after review')
	with pytest.raises(OSError,match='changed after'):inst.install_application(spy_archive(tmp_path),plan=plan)
	assert plan.paths.archive.read_bytes()==b'Arrived after review'
	uninstall=maintenance.review_uninstall();plan.paths.archive.write_bytes(b'Changed again')
	with pytest.raises(OSError,match='changed after'):maintenance.uninstall_application(uninstall)
	assert plan.paths.archive.exists()


def test_version_warnings_are_advisory_and_probe_uses_chosen_python(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify version warnings are advisory and probe uses chosen python.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	calls=[]
	rows=[[item[0],'Detected','999.0',''] for item in dependencies.PACKAGES]
	data=dict(version=[3,9,0],executable='/env/python',packages=rows)
	def run(command: object, **kwargs: object) -> object:
		"""Simulate a subprocess result for the enclosing test.

		Parameters
		----------
		command : object
			Command name, callback or source command to process.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		calls.append((command,kwargs));return SimpleNamespace(returncode=0,stdout=json.dumps(data),stderr='')
	monkeypatch.setattr(dependencies.subprocess,'run',run)
	report=dependencies.scan_python(Path('/env/python'),windows=False)
	assert report.warnings and any(item.status=='Version warning' for item in report.packages)
	assert calls[0][0][0]=='/env/python' and calls[0][1]['shell'] is False


@pytest.mark.parametrize('changed',[False,True])
def test_windows_uninstall_preserves_other_handlers_and_user_choice(monkeypatch: pytest.MonkeyPatch,changed: bool) -> None:
	"""Verify windows uninstall preserves other handlers and user choice.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	changed : bool
		Whether the underlying source or state has changed.
	"""
	import sys
	from tyx.platform import windows_installation as windows
	values={}
	def put(path: str,name: str,value: object) -> None:
		"""Return the put for the maintenance.

		Parameters
		----------
		path : str
			Filesystem path of the file or directory being processed.
		name : str
			Name of the requested item, field or resource.
		value : object
			Value to validate, assign or convert.
		"""
		parts=path.split('\\')
		for count in range(1,len(parts)+1):values.setdefault('\\'.join(parts[:count]),{})
		values[path][name]=value
	paths=inst.InstallPaths(Path('/app/tyx.pyz'),Path('/menu/TyX.lnk'),Path('/app/tyx.ico'),None,'win32')
	for path,name,value in windows.registry_entries(paths,Path('/python.exe')):put(path,name,b'' if value is None else value)
	put(r'Software\Classes\.typ\OpenWithProgids','Other.Document',b'')
	put(r'Software\Classes\.typz\UserChoice','ProgId','Other.Document')
	put(r'Software\RegisteredApplications','Other app','Other capabilities')
	class Key:
		def __init__(self,path: str) -> None:
			"""Initialize the key.

			Parameters
			----------
			path : str
				Filesystem path of the file or directory being processed.
			"""
			self.path=path
		def __enter__(self) -> Key:
			"""Return this instance for context-managed resource use.

			Returns
			-------
			Key
				This instance for context-managed resource use.
			"""
			return self
		def __exit__(self,*args: object) -> None:
			"""Release resources when leaving the managed context.

			Parameters
			----------
			*args : tuple, optional
				Additional positional values supplied by the caller.
			"""
			pass
	def open_key(hive: str,path: str,*args: object) -> Key:
		"""Open the key.

		Parameters
		----------
		hive : str
			Windows registry hive containing the application registration.
		path : str
			Filesystem path of the file or directory being processed.
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		Key
			Fixture or simulated result consumed by the test.
		"""
		assert hive=='USER'
		if path not in values:raise FileNotFoundError(path)
		return Key(path)
	def query(key: Key,name: str) -> tuple[object,int]:
		"""Return the query for the maintenance.

		Parameters
		----------
		key : Key
			Key identifying the requested item or cached result.
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		tuple[object, int]
			The query for the maintenance.
		"""
		if name not in values[key.path]:raise FileNotFoundError(name)
		return values[key.path][name],1
	def children(path: str) -> list[str]:
		"""Return the children for the maintenance.

		Parameters
		----------
		path : str
			Filesystem path of the file or directory being processed.

		Returns
		-------
		list[str]
			The children for the maintenance.
		"""
		prefix=path+'\\';return sorted({other[len(prefix):].split('\\')[0] for other in values if other.startswith(prefix)})
	def enum_value(key: Key,index: int) -> tuple[str,object,int]:
		"""Return the enum value for the maintenance.

		Parameters
		----------
		key : Key
			Key identifying the requested item or cached result.
		index : int
			Index identifying the requested item or source position.

		Returns
		-------
		tuple[str, object, int]
			The enum value for the maintenance.
		"""
		try:name,value=list(values[key.path].items())[index];return name,value,1
		except IndexError:raise OSError('End')
	def enum_key(key: Key,index: int) -> str:
		"""Return the enum key for the maintenance.

		Parameters
		----------
		key : Key
			Key identifying the requested item or cached result.
		index : int
			Index identifying the requested item or source position.

		Returns
		-------
		str
			The enum key for the maintenance.
		"""
		try:return children(key.path)[index]
		except IndexError:raise OSError('End')
	def delete_value(key: Key,name: str) -> None:
		"""Delete the value.

		Parameters
		----------
		key : Key
			Key identifying the requested item or cached result.
		name : str
			Name of the requested item, field or resource.
		"""
		del values[key.path][name]
	def delete_key(hive: str,path: str) -> None:
		"""Delete the key.

		Parameters
		----------
		hive : str
			Windows registry hive containing the application registration.
		path : str
			Filesystem path of the file or directory being processed.
		"""
		assert not values[path] and not children(path);del values[path]
	fake=SimpleNamespace(HKEY_CURRENT_USER='USER',KEY_QUERY_VALUE=1,KEY_SET_VALUE=2,OpenKey=open_key,QueryValueEx=query,EnumValue=enum_value,EnumKey=enum_key,DeleteValue=delete_value,DeleteKey=delete_key,QueryInfoKey=lambda key:(len(children(key.path)),len(values[key.path]),0))
	monkeypatch.setitem(sys.modules,'winreg',fake)
	entries=tuple(windows.removal_registry())
	assert not any('UserChoice' in path for path,_,_ in entries)
	if changed:
		values[r'Software\RegisteredApplications']['TyX']='Changed after review'
		values[r'Software\Classes\.typz']['']='Other.Document'
	assert bool(windows.unregister_application(entries))==changed
	if changed:assert values[r'Software\Classes\.typz']['']=='Other.Document'
	assert r'Software\Classes\TyX.Document' not in values
	assert r'Software\TyX' not in values
	assert values[r'Software\Classes\.typz\UserChoice']['ProgId']=='Other.Document'
	assert values[r'Software\Classes\.typ\OpenWithProgids']['Other.Document']==b''
	assert values[r'Software\RegisteredApplications']['Other app']=='Other capabilities'
	assert values[r'Software\Classes\.typz']['Content Type']==inst.PROJECT_MIME
