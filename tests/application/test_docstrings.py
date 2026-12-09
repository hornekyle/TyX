"""Regression coverage for required NumPy-style function documentation."""
from __future__ import annotations
from pathlib import Path
import pytest

pytest.importorskip("numpydoc")
from tools.check_style import check_file


def test_missing_docstrings_are_reported_for_nested_functions(tmp_path: Path) -> None:
	"""Verify that undocumented nested callbacks fail the style check.

	Parameters
	----------
	tmp_path : pathlib.Path
		Temporary directory containing a synthetic Python module.
	"""
	path=tmp_path/'callbacks.py'
	path.write_text('def outer() -> None:\n\t"""Register the callback."""\n\tdef callback() -> None:\n\t\tpass\n')
	issues=check_file(path)
	assert len(issues)==1 and 'missing function docstring' in issues[0]


def test_value_return_requires_a_numpy_returns_section(tmp_path: Path) -> None:
	"""Verify that value-returning functions document their result contract.

	Parameters
	----------
	tmp_path : pathlib.Path
		Temporary directory containing a synthetic Python module.
	"""
	path=tmp_path/'result.py';source='def answer() -> int:\n\t"""Return the answer."""\n\treturn 42\n'
	path.write_text(source)
	assert any('missing NumPy Returns section' in issue for issue in check_file(path))
	path.write_text(source.replace('Return the answer."""','Return the answer.\n\n\tReturns\n\t-------\n\tint\n\t\tThe computed answer.\n\t"""'))
	assert not check_file(path)


def test_nested_yields_do_not_change_the_outer_return_contract(tmp_path: Path) -> None:
	"""Verify separate return contracts for outer and nested generators.

	Parameters
	----------
	tmp_path : pathlib.Path
		Temporary directory containing a synthetic Python module.
	"""
	path=tmp_path/'generator.py'
	path.write_text('def outer() -> object:\n\t"""Return a generator.\n\n\tReturns\n\t-------\n\tobject\n\t\tGenerator produced by the nested function.\n\t"""\n\tdef inner() -> object:\n\t\t"""Yield the first value.\n\n\t\tYields\n\t\t------\n\t\tint\n\t\t\tThe first value.\n\t\t"""\n\t\tyield 1\n\treturn inner()\n')
	assert not check_file(path)
