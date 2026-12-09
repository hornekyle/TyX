# Python source conventions

Use tabs for Python block and continuation indentation. The editor configuration
uses four-column display tabs. Whitespace inside embedded scripts, document
fixtures and other string data is part of the data and must be preserved.

Use NumPy-style docstrings for every named Python function and method, including
constructors, private helpers, nested callbacks, test functions and fixtures.
Existing module and class documentation follows the same format:

- Start with a concise, one-line summary ending with a period.
- Document function inputs under `Parameters`, with types and useful descriptions.
- Document constructor parameters in the `__init__` docstring; a class
  docstring may additionally describe how the complete instance is used.
- Describe nontrivial results under `Returns`; use `Yields` for generators.
- Keep longer explanations under the extended summary or `Notes`. Preserve
  examples and describe exceptions under `Raises` when useful.
- Use tabs for source indentation, including indentation inside docstrings.
  Standard docstring readers expand these tabs when cleaning the docstring.

Install development checks with `python -m pip install '.[test,quality]'`, then run:

```sh
python tools/check_style.py
python tools/check_types.py
python -m pytest -q
```

GUI tests require a Tk display, such as a local desktop or Xvfb. Application users
do not need NumPy or numpydoc installed; numpydoc is a development-only dependency.

Keep the purpose summary brief and specific to the implementation. Document all
parameters except `self` and `cls`, and include Returns for non-None return
contracts or Yields for generator fixtures and traversals. Lambda expressions
and source strings used as test data are outside the named-function inventory.
The style checker rejects missing function docstrings and incomplete sections.
See `DOCSTRING_INVENTORY.md` for the completed baseline documentation pass.

## Type annotations

Annotate every named function, including private helpers, nested callbacks,
tests and benchmark entry points. `self` and `cls` use their enclosing class's
implicit type. Lambdas take their types from their surrounding callable context.
Use collection interfaces such as `Iterable` or `Sequence` where callers need
not supply a specific container implementation. Keep optional absence explicit.

Each API should have one result contract. Use separate functions for PDF data
and PNG pages, or plain text edits and undo records; avoid a flag that selects
between unrelated result types. Use typed records for structured results, and
keep scanning cursors and published parser collections consistent in type.

Postpone annotations and use `TYPE_CHECKING` imports when an annotation would
otherwise introduce a cycle or load an optional subsystem during startup.
Keep D-Bus wire signatures in `wire_signature`, separate from Python hints.
Use `Any` only at a genuinely dynamic foreign boundary, such as Tk option
keywords or D-Bus payloads, and normalize results before exposing them to core
code. Do not add blanket ignores to make a checker pass.

`tools/check_types.py` audits complete signatures in every project Python file,
then runs mypy in strict mode for the files listed in `pyproject.toml`. That set
covers the document model, syntax/scanners, undo, rendering/compilation, search,
readability/statistics, incremental updates, prose ranges, layout/indentation,
markup styling, and supporting type records. The GUI has complete signatures
and runtime regression coverage; whole-application strict checking of its
dynamic Tk integration remains outside this checked set.

## Package boundaries

Read `ARCHITECTURE.md` before adding a subsystem. Put pure source logic in
`tyx/core`, worker services in `tyx/services`, state and orchestration in
`tyx/application`, persistence in `tyx/settings`, desktop integration in
`tyx/platform`, and widgets/controllers in `tyx/ui`. Import canonical paths
in new code; `tyx/_compat` exists only for older clients. Tests mirror these
packages. Dependency boundary tests run as part of the regular suite.

Strict checking now includes all of `tyx/core`, shared document/workspace state,
typed settings records, storage, migrations and native LyX inspection.
