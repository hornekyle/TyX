"""Check Python tab indentation and NumPy docstring structure without imports."""
from __future__ import annotations

import ast
import io
from pathlib import Path
import re
import tokenize
from numpydoc.docscrape import NumpyDocString

ROOT = Path(__file__).resolve().parents[1]


def has_yield(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
	"""Identify yields in this function while excluding nested definitions.

	Parameters
	----------
	node : ast.FunctionDef or ast.AsyncFunctionDef
		Function whose own body is checked for yield expressions.

	Returns
	-------
	bool
		Whether this function directly yields values.
	"""
	pending=list(node.body)
	while pending:
		current=pending.pop()
		if isinstance(current,(ast.Yield,ast.YieldFrom)):return True
		if isinstance(current,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)):continue
		pending.extend(ast.iter_child_nodes(current))
	return False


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
	Every named function must have a brief NumPy-style docstring.
	Parameters and nonempty return contracts must match the signature.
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
			if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
				issues.append(f'{path}:{node.lineno}: missing function docstring')
			continue
		parsed = NumpyDocString(doc)
		location = f'{path}:{getattr(node, "lineno", 1)}'
		if len(parsed['Summary']) != 1 or len(parsed['Summary'][0]) > 75 or not parsed['Summary'][0].endswith('.'):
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
			section='Yields' if has_yield(node) else 'Returns'
			annotation=ast.unparse(node.returns) if node.returns is not None else 'None'
			if (section=='Yields' or annotation not in ('None','NoneType')) and not parsed[section]:
				issues.append(f'{location}: missing NumPy {section} section')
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
