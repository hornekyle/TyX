"""Check Python tab indentation and NumPy docstring structure without imports."""
from __future__ import annotations

import ast
import io
from pathlib import Path
import re
import tokenize
from numpydoc.docscrape import NumpyDocString

ROOT = Path(__file__).resolve().parents[1]


def check_file(path: Path) -> list[str]:
	"""Check one source file while protecting multiline string data.

	Parameters
	----------
	path : pathlib.Path
		Python source file to parse and inspect without importing it.

	Returns
	-------
	list of str
		Indentation and documentation issues, with source locations.

	Notes
	-----
	Undocumented objects are outside this migration's scope. Existing
	docstrings must have a short summary and complete parameter sections.
	"""
	source = path.read_text(encoding='utf-8')
	tree = ast.parse(source, filename=str(path))
	protected = set()
	for token in tokenize.generate_tokens(io.StringIO(source).readline):
		if token.type == tokenize.STRING and token.end[0] > token.start[0]:
			protected.update(range(token.start[0] + 1, token.end[0] + 1))
	issues = []
	for line, text in enumerate(source.splitlines(), 1):
		prefix = re.match(r'[ \t]*', text).group()
		if line not in protected and ' ' in prefix:
			issues.append(f'{path}:{line}: Python indentation contains spaces')
	for node in ast.walk(tree):
		if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
			continue
		doc = ast.get_docstring(node)
		if not doc:
			continue
		parsed = NumpyDocString(doc)
		location = f'{path}:{getattr(node, "lineno", 1)}'
		if len(parsed['Summary']) != 1 or len(parsed['Summary'][0]) > 75:
			issues.append(f'{location}: use a one-line summary of at most 75 characters')
		for section in ('Parameters', 'Returns', 'Yields'):
			for item in parsed[section]:
				if not item.type or not item.desc:
					issues.append(f'{location}: incomplete {section} entry {item.name!r}')
		if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
			args = node.args
			expected = [a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs] if a.arg not in ('self', 'cls')]
			if args.vararg:
				expected.append('*' + args.vararg.arg)
			if args.kwarg:
				expected.append('**' + args.kwarg.arg)
			if [item.name for item in parsed['Parameters']] != expected:
				issues.append(f'{location}: Parameters do not match the function signature')
	return issues


def main() -> int:
	"""Check project Python files and print the validation result.

	Returns
	-------
	int
		Zero when all checks pass, or one when any issue is found.
	"""
	paths = [path for path in sorted(ROOT.rglob('*.py'))
		if not any(part.startswith('.') or part in ('__pycache__', 'venv', 'build', 'dist') or part.endswith('.egg-info') for part in path.relative_to(ROOT).parts)]
	issues = [issue for path in paths for issue in check_file(path)]
	for issue in issues:
		print(issue)
	if not issues:
		print(f'{len(paths)} Python files passed tab and NumPy docstring checks.')
	return int(bool(issues))


if __name__ == '__main__':
	raise SystemExit(main())
