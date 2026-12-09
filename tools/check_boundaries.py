"""Check runtime package dependencies without importing the application."""
from __future__ import annotations
import ast
from importlib.util import resolve_name
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FORBIDDEN={
	'core':('tyx.ui','tkinter','PIL.ImageTk','tyx.application','tyx.services'),
	'settings':('tyx.ui','tkinter','PIL.ImageTk','tyx.application','tyx.services'),
	'services':('tyx.ui','tkinter','PIL.ImageTk','tyx.application'),
	'application':('tyx.ui','tkinter','PIL.ImageTk'),
}


def runtime_imports(source: str, module: str) -> list[tuple[int,str]]:
	"""Collect imports, including local and exception-handler imports.

	Parameters
	----------
	source : str
		Python source to inspect without execution.
	module : str
		Qualified module name used to resolve relative imports.

	Returns
	-------
	list of tuple of int and str
		Source line and import target; type-only branches are excluded.
	"""
	imports: list[tuple[int,str]]=[]
	class Visitor(ast.NodeVisitor):
		def visit_If(self, node: ast.If) -> None:
			"""Visit the if.

			Parameters
			----------
			node : ast.If
				Parsed syntax node to inspect or translate.
			"""
			if ast.unparse(node.test) in ('TYPE_CHECKING','typing.TYPE_CHECKING'):
				for child in node.orelse:self.visit(child)
			else:self.generic_visit(node)

		def visit_Import(self, node: ast.Import) -> None:
			"""Visit the import.

			Parameters
			----------
			node : ast.Import
				Parsed syntax node to inspect or translate.
			"""
			imports.extend((node.lineno,alias.name) for alias in node.names)

		def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
			"""Visit the import from.

			Parameters
			----------
			node : ast.ImportFrom
				Parsed syntax node to inspect or translate.
			"""
			name=node.module or ''
			if node.level:name=resolve_name('.'*node.level+name,module.rpartition('.')[0])
			imports.append((node.lineno,name))
			imports.extend((node.lineno,name+'.'+alias.name) for alias in node.names if alias.name!='*')
	Visitor().visit(ast.parse(source))
	return imports


def check_file(path: Path, root: Path=ROOT) -> list[str]:
	"""Check a module against the documented direction of dependencies.

	Parameters
	----------
	path : pathlib.Path
		Python source module to check.
	root : pathlib.Path, optional
		Project root used to resolve module names.

	Returns
	-------
	list of str
		Violations with source location and forbidden dependency.
	"""
	relative=path.relative_to(root);parts=relative.with_suffix('').parts
	if len(parts)<3 or parts[0]!='tyx':return []
	layer=parts[1];module='.'.join(parts)
	# This is the explicit GUI bootstrap; ordinary CLI conversion stays lazy.
	if module=='tyx.application.cli':return []
	forbidden=FORBIDDEN.get(layer,())
	return sorted({f'{relative}:{line}: {layer} must not import {target}'
		for line,target in runtime_imports(path.read_text(encoding='utf-8'),module)
		if any(target==name or target.startswith(name+'.') for name in forbidden)})


def main() -> int:
	"""Run the check boundaries entry point.

	Returns
	-------
	int
		Integer result of the requested calculation or lookup.
	"""
	errors=[error for layer in FORBIDDEN for path in sorted((ROOT/'tyx'/layer).rglob('*.py')) for error in check_file(path)]
	if errors:
		print('\n'.join(errors));return 1
	print('Core, settings, services and application runtime boundaries passed (CLI bootstrap excepted).')
	return 0


if __name__=='__main__':raise SystemExit(main())
