"""Enforce ownership and dependency boundaries introduced by the refactor."""
from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from tyx.application.documents import DocumentSession
from tyx.application.workspace import DocumentWorkspace
from tyx.core.document import Document
from tyx.settings.migrations import migrate_settings
from tyx.settings.preferences import Preferences


@pytest.mark.parametrize('package', ['core', 'settings', 'services','application'])
def test_runtime_dependencies_respect_package_boundaries(package: str) -> None:
	"""Verify runtime dependencies respect package boundaries.

	Parameters
	----------
	package : str
		Test case package supplied to this regression check.
	"""
	from tools.check_boundaries import check_file
	root=Path(__file__).parents[2]
	errors=[error for path in (root/'tyx'/package).rglob('*.py') for error in check_file(path,root)]
	assert not errors,'\n'.join(errors)


def test_boundary_checker_sees_nested_imports_and_type_checking_else() -> None:
	"""Verify boundary checker sees nested imports and type checking else."""
	from tools.check_boundaries import runtime_imports
	source='''from typing import TYPE_CHECKING
if TYPE_CHECKING:
 from tyx.ui import app
else:
 from tyx import ui
try:
 pass
except ImportError:
 import tkinter

def deferred():
 from ..ui import app
'''
	imports={name for line,name in runtime_imports(source,'tyx.services.example')}
	assert {'tyx.ui','tkinter','tyx.ui.app'}<=imports
	assert 'tyx.ui.app' not in {name for line,name in runtime_imports('if TYPE_CHECKING:\n from tyx.ui import app','tyx.core.example')}


def test_action_catalog_aliases_share_one_settings_owned_definition() -> None:
	"""Verify action catalog aliases share one settings owned definition."""
	import tyx.actions as legacy
	import tyx.application.actions as application
	from tyx.settings import action_catalog, keybindings
	assert legacy is application is action_catalog
	assert keybindings.ACTIONS is action_catalog.ACTIONS
	assert keybindings.DEFAULTS is action_catalog.DEFAULTS


def test_component_widgets_delegate_image_resources_to_preview_owner() -> None:
	"""Verify component widgets delegate image resources to preview owner."""
	root=Path(__file__).parents[2]/'tyx/ui/components'
	private={'_equation_photo','_equation_photo_key','_equation_image_name'}
	for name in ('widgets.py','equation.py','blocks.py','arguments.py'):
		tree=ast.parse((root/name).read_text())
		assert not any(isinstance(node,ast.Attribute) and node.attr in private for node in ast.walk(tree)),name


def test_settings_and_models_work_without_loading_gui(tmp_path: Path) -> None:
	"""Verify settings and models work without loading GUI.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	code = '''import sys
from dataclasses import replace
from pathlib import Path
from tyx.settings.preferences import Preferences
from tyx.application.documents import DocumentSession
from tyx.core.document import Document
prefs = Preferences(Path(sys.argv[1]))
prefs.update(build=replace(prefs.snapshot().build, render_threads=6))
assert prefs.render_threads == 6
assert DocumentSession(Document('source'), 1).document.text == 'source'
assert not any(name == 'tkinter' or name.startswith(('tkinter.', 'tyx.ui.', 'PIL.')) for name in sys.modules)
'''
	subprocess.run([sys.executable, '-c', code, str(tmp_path / 'prefs.json')], check=True, timeout=15)


def test_settings_write_failure_preserves_memory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify settings write failure preserves memory.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	prefs = Preferences(tmp_path / 'prefs.json')
	before = prefs.snapshot()
	def fail(values: object) -> None:
		"""Raise the failure required by this regression case.

		Parameters
		----------
		values : object
			Values supplied for validation, lookup or assignment.
		"""
		raise OSError('read only')
	monkeypatch.setattr(prefs.store, 'write', fail)
	with pytest.raises(OSError): prefs.update(build=replace(before.build, render_threads=6))
	assert prefs.snapshot() == before


def test_settings_group_updates_preserve_other_groups(tmp_path: Path) -> None:
	"""Verify settings group updates preserve other groups.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs = Preferences(tmp_path / 'prefs.json'); before = prefs.snapshot()
	prefs.update(build=replace(before.build, render_threads=6))
	after = prefs.snapshot()
	assert after.build.render_threads == 6
	assert after.editing == before.editing and after.workspace == before.workspace
	assert Preferences(prefs.path).snapshot() == after


def test_settings_migration_is_idempotent_and_keeps_user_choices() -> None:
	"""Verify settings migration is idempotent and keeps user choices."""
	values = {'tab_width': 8, 'theme': 'KDE Union', 'preview_root': '/chosen', 'render_threads': 6,
		'shortcuts': {'toggle_outline': '<Control-F8>'}}
	migrated = migrate_settings(values)
	assert migrated == migrate_settings(migrated)
	assert migrated['preview_root'] == '/chosen' and migrated['render_threads'] == 6
	assert values['tab_width'] == 8 and migrated['tab_width'] == 4


def test_document_registry_and_view_membership(tmp_path: Path) -> None:
	"""Verify document registry and view membership.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	session = DocumentSession(Document('shared', tmp_path / 'doc.typ'), 3)
	workspace = DocumentWorkspace(); workspace.add(session)
	first = SimpleNamespace(session=session, name='first'); second = SimpleNamespace(session=session, name='second')
	session.add_view(first); session.add_view(first); session.add_view(second)
	assert len(session.views) == 2 and session.primary_view is first
	assert workspace.find(session.document.path) is session
	with pytest.raises(ValueError): workspace.add(session)
	session.remove_view(first)
	assert session.primary_view is second
	workspace.remove(session); assert workspace.documents == []


def test_legacy_imports_resolve_to_canonical_modules() -> None:
	"""Verify legacy imports resolve to canonical modules."""
	import tyx.document as legacy
	import tyx.core.document as canonical
	assert legacy is canonical


def test_model_view_registration_uses_no_concrete_gui_types() -> None:
	"""Verify model view registration uses no concrete GUI types."""
	root=Path(__file__).parents[2]/'tyx/application'
	for name in ('documents.py','workspace.py','view_contracts.py'):
		tree=ast.parse((root/name).read_text())
		for node in ast.walk(tree):
			if isinstance(node,ast.ImportFrom):assert not (node.module or '').startswith('tyx.ui'),name
			if isinstance(node,ast.Import):assert not any(alias.name.startswith('tyx.ui') for alias in node.names),name


def test_component_implementations_do_not_import_the_compatibility_facade() -> None:
	"""Verify component implementations do not import the compatibility facade."""
	root=Path(__file__).parents[2]/'tyx/ui'
	for path in root.rglob('*.py'):
		if path==root/'components/widgets.py':continue
		tree=ast.parse(path.read_text())
		for node in ast.walk(tree):
			if isinstance(node,ast.ImportFrom):assert node.module!='tyx.ui.components.widgets',path
			if isinstance(node,ast.Import):assert not any(alias.name=='tyx.ui.components.widgets' for alias in node.names),path


def test_minimal_registered_view_preserves_membership_and_rejects_wrong_owner() -> None:
	"""Verify minimal registered view retains membership and rejects wrong owner."""
	from dataclasses import dataclass
	@dataclass
	class Pane:
		session: object
		marker: str
	session=DocumentSession[Pane](Document('source'),0)
	workspace=DocumentWorkspace[Pane]();workspace.add(session)
	view=Pane(session,'example');session.add_view(view)
	assert session.primary_view.marker=='example'
	with pytest.raises(ValueError):session.add_view(Pane(object(),'wrong owner'))
	session.remove_view(view);assert not session.views
