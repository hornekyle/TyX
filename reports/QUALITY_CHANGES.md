# Code detection and typing — TyX 0.25.3

Typing in code now uses bounded reparsing and local decoration, with guarded
fallback for outer-boundary, navigation, folding and include/import changes.
Preview-context refreshes are coalesced after declarations change, including undo
and redo. Argument fields share one syntax index across their styling pass.

Complete conditionals, while loops, context expressions, chained calls, embedded
declarations and nested quoted/content regions are recognized. Stale command and
reference boundaries at prose/code edges are also guarded. Detection examples
compile with native Typst; random edit tests compare the complete resulting index
with a fresh scan. Model/application checks, GUI regressions, tab/docstring audits
and configured strict type checks pass. See PERFORMANCE_AUDIT.md for scope and
measurements (about 65–70 ms down to 7–8 ms per tested code keystroke).

---

# Newline responsiveness — TyX 0.25.2

Safe prose and blank-line splits and Enter at list-line ends now use incremental
indexing and projection. Cached source line starts replace repeated long Tk
character walks for position mapping. Reference line numbers shift without
navigation-tree rebuilding; folded previews and list spacers retain identity.
Structural/formatting-sensitive edits keep conservative parsing and layout.

On the 750-line test document, median Enter latency fell from 262–307 ms to
7–8 ms. See PERFORMANCE_AUDIT.md for the measurements and their scope.

---

# List continuation spacing — TyX 0.25.1

The first separator space or tab after an item identifier advances to the next
configured tab stop. Bullets and enumerations wrap to that stop; definitions
wrap one tab width beyond each source line's leading indentation, independently
of the term length. Additional separator spaces stay unchanged.

Transparent spacers provide exact advances even when a marker ends less than
one ordinary space before a stop. Each spacer occupies one source character;
source mappings, text reads, clipboard operations and undo retain the original
space or tab. Existing folded fragments and open editors refresh their spacing
when zoom, body fonts or tab width changes. Source view shows literal whitespace.

Validation: all 46 focused GUI checks pass, including real wrapped-line positions,
nested fields, Unicode source mappings, separator deletion/undo, clipboard and
source view. Style/signature audits pass for all 395 Python files; all 35 configured
modules pass strict type checking. The full suite reports 878 passes and one
existing figure-scrolling size-fixture failure (374 px versus a 377 px viewport),
reproduced unchanged against TyX 0.25.0 in this display environment.

---

# Structural refactor — TyX 0.25.0

The source now uses `core`, `application`, `services`, `settings`, `platform` and
`ui` packages. All 118 implementation modules moved to canonical paths, with
isolated compatibility imports for existing clients. Tests mirror these packages.
See `ARCHITECTURE.md` for ownership and dependency rules.

Shared document sessions are separate from individual panes. Explicit editing,
preview, file, reference, workspace, appearance, build and layout controllers
replace the large application's mixed responsibilities. Preview registrations
and layout capabilities replace private editor inspection and fake gutter objects.

Settings use typed groups, independent migrations/validation and atomic storage.
Lexical primitives, prose extraction, file observation, merging and desktop
palette discovery are independent of widgets. The installer, zipapp and spawned
processes support the nested package layout.

Existing source behavior, user settings, thread configuration, tabs, NumPy
docstrings and complete function signatures are retained. Strict mypy coverage
expands from 22 to 35 modules, including the entire core and shared state/storage.
All 2,154 named functions retain complete signatures across 395 Python files.
New tests cover dependency boundaries, GUI-free settings, failure atomicity,
migration idempotence, document membership, shared split state and preview queueing.

---

# Function typing — TyX 0.24.0

All 1,926 named functions have parameter and return annotations, including
nested helpers, test fixtures, tools and benchmarks. All 2,336 explicit
parameters are annotated; `self` and `cls` retain their implicit class types.
The existing tabs and NumPy docstring conventions are preserved. There are no
new application dependencies, and Python 3.10 remains the minimum version.

## Predictable result contracts

- `compile_source` produces PDF `bytes`. `compile_pages` produces a tuple of PNG
  page buffers, even for one page. Native Typst's bytes/list distinction is
  normalized at the compilation boundary. Previews retain their one-page rule.
- `apply_edits` produces text. `record_edits` produces text and an `EditBatch`,
  including an empty batch for an unchanged edit. Callers no longer select the
  return type with `record=True`.
- `ModalDialog.show` runs the modal lifecycle and returns `None`. Each prompt
  owns a concrete result. Message choices are strings; the existing Yes/No,
  Yes/No/Cancel, string and color helpers retain their respective public result
  contracts. Menu mutations discard callback results, and shortcut execution
  consistently reports whether it handled an action.
- Scrollbar commands return `None`; viewport queries use the editor's query API.
  File sorting uses one fixed key shape. Typed text/index/line helpers separate
  editor queries from the foreign Tcl widget-command protocol.
- Incremental indexing uses specific functions for spans, targets, figures,
  commands and list items instead of a recursive function that returned its
  input's changing type. Parser staging collections are separate from published
  span/comment lists.
- An explicit `DiskBaseline` record replaces the untyped save sentinel. A
  reviewed missing file is `DiskBaseline(None)`; omitting the baseline uses the
  document's loaded disk state.
- Explicit active-view properties replace dynamically generated properties.
  Typed dictionaries describe statistics, desktop palettes, theme settings and
  editor font settings; help navigation uses a recursive typed record.
- Python hints and D-Bus signatures are separate. The optional desktop service
  still exports the same wire methods, properties and signals.

Not-found results, cancellation and Tk event propagation remain explicit optional
contracts. They do not select between unrelated successful result formats.
Arbitrary Tk option values and heterogeneous foreign protocol payloads retain
limited dynamic annotations at those boundaries.

## Checks and scope

`tools/check_types.py` verifies complete signatures across all 219 Python files
and runs strict mypy checking on 22 configured files (21 core/support modules
and the checker). `tools/check_style.py` validates tab indentation and NumPy
docstrings across the same source tree. The package includes `py.typed`.

The GUI and tests have complete signatures and runtime coverage. Strict
whole-application checking of the dynamic Tk integration is not claimed; the
configured static-check scope is explicit in `pyproject.toml`.

The wheel-routing regression fixture now uses genuinely multiline equation
content to produce a tall autosized editor. Manually setting a single-line
editor's height contradicts the existing autosizing behavior. D-Bus test
services and dialog test helpers were updated for the typed internal APIs.

- All 851 tests passed with native Typst, a live Tk display (1920 × 1440), and
  the optional private D-Bus transport available.
- A follow-up run of all 12 prompt/result-contract cases passed after preserving
  the standard message-box ``"ok"`` return value.
- All 219 Python files passed the signature and tab/NumPy docstring audits.
- All 22 configured files passed strict mypy checking.
- Every Python file parses using Python 3.10 syntax.
- The executable archive passed a GUI/resources smoke test with a spawned
  rendering process and native PNG output, and its CLI help works.

The test environment reports one deprecation warning from the externally
installed AnyIO pytest plugin; there are no test failures.
