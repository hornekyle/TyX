"""Audit every named function and strictly check the document/rendering core."""
from __future__ import annotations

import ast
from pathlib import Path
import subprocess
import sys
from collections.abc import Iterator

ROOT = Path(__file__).resolve().parents[1]


def python_files() -> Iterator[Path]:
	"""Return the python files for the check types.

	Yields
	------
	Path
		The python files for the check types.
	"""
	for path in sorted(ROOT.rglob('*.py')):
		if not any(part.startswith('.') or part in ('__pycache__', 'build', 'dist', 'venv', 'typings') for part in path.relative_to(ROOT).parts):
			yield path


def signature_errors(path: Path) -> list[str]:
	"""Return the signature errors for the check types.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	list[str]
		The signature errors for the check types.
	"""
	errors: list[str] = []
	for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'), filename=str(path))):
		if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): continue
		args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
		args.extend(arg for arg in (node.args.vararg, node.args.kwarg) if arg is not None)
		missing = [arg.arg for arg in args if arg.arg not in ('self', 'cls') and arg.annotation is None]
		if node.returns is None: missing.append('return')
		if missing:
			errors.append(f'{path.relative_to(ROOT)}:{node.lineno}: {node.name}: missing {", ".join(missing)}')
	return errors


def main() -> int:
	"""Run the check types entry point.

	Returns
	-------
	int
		Integer result of the requested calculation or lookup.
	"""
	paths = list(python_files())
	errors = [error for path in paths for error in signature_errors(path)]
	if errors:
		print('\n'.join(errors))
		return 1
	print(f'{len(paths)} Python files have complete function signatures.', flush=True)
	return subprocess.call([sys.executable, '-m', 'mypy', '--config-file', str(ROOT / 'pyproject.toml')], cwd=ROOT)


if __name__ == '__main__':
	raise SystemExit(main())
