from __future__ import annotations
from tyx.services.preview_context import equation_context, import_bindings


def test_transitive_local_bindings_retain_required_import_only() -> None:
	"""Verify transitive local bindings retain required import only."""
	context = ('#import "layout.typ": styler\n#import "math.typ": mass\n'
		'#let force(a) = mass * a\n#let unused = unknown()')
	selected = equation_context(context, '$ #force(2) $')
	assert 'math.typ' in selected
	assert '#let force' in selected
	assert 'layout.typ' not in selected
	assert 'unused' not in selected


def test_aliases_modules_and_packages() -> None:
	"""Verify aliases modules and packages."""
	assert import_bindings('#import "math.typ": mass as m') == {'m'}
	assert import_bindings('#import "math.typ" as mechanics') == {'mechanics'}
	assert import_bindings('#import "math.typ"') == {'math'}
	assert import_bindings('#import "@preview/example:1.0.0"') == {'example'}


def test_wildcard_and_dynamic_eval_are_conservative() -> None:
	"""Verify wildcard and dynamic eval are conservative."""
	context = '#import "math.typ": *\n#let unused = 2'
	assert 'math.typ' in equation_context(context, '$x$')
	assert equation_context(context, '$ #eval("x") $') == context


def test_explicit_builtin_shadowing_is_preserved() -> None:
	"""Verify explicit builtin shadowing is preserved."""
	assert 'pi' in equation_context('#import "values.typ": pi', '$pi$')


def test_context_analysis_is_reused_without_retaining_mutable_indexes() -> None:
	"""Verify context analysis is reused without retaining mutable indexes."""
	from tyx.services.preview_context import cached_context
	cached_context.cache_clear()
	context = '#let mass = 2\n#let force(a) = mass * a'
	assert 'force' in equation_context(context, '$ #force(2) $')
	assert equation_context(context, '$mass$') == '#let mass = 2'
	assert cached_context.cache_info().misses == 1
	assert cached_context.cache_info().hits == 1
	assert equation_context(context.replace('2','3'), '$mass$') == '#let mass = 3'
	assert isinstance(cached_context(context)[0][1], frozenset)


def test_context_cache_limits_entries_and_bypasses_large_contexts() -> None:
	"""Verify context cache limits entries and bypasses large contexts."""
	from tyx.services.preview_context import cached_context, MAX_CACHED_CONTEXT_CHARS
	cached_context.cache_clear()
	for number in range(12):equation_context(f'#let mass = {number}', '$mass$')
	assert cached_context.cache_info().currsize == 8
	before = cached_context.cache_info()
	large = '//'+ 'x'*MAX_CACHED_CONTEXT_CHARS+'\n#let mass = 5'
	assert equation_context(large, '$mass$') == '#let mass = 5'
	assert cached_context.cache_info() == before
