# TyX 0.43.7 architecture review

The main separation of responsibilities is sound: document and syntax code is
independent of Tk, worker services do not construct widgets, document sessions
hold shared state, and views and controllers own presentation and interaction.
This pass made targeted boundary corrections while preserving editing behavior.

## Corrections made

| Finding | Change |
| --- | --- |
| Shortcut settings imported action definitions from the application layer. | Moved the shared definitions into `settings/action_catalog.py`. Both historical action import paths resolve to the same module, preserving dictionary and module identity. |
| Equation widgets reached into existing labels' private photo fields to transfer and release images. | Moved adoption and clearing into `ui/preview/controller.py`, through explicit application methods. Widgets retain responsibility for draft source and request state. Image cleanup and cache decisions remain with the preview owner. |
| Controller, fragment and widget files retained copied imports unrelated to their responsibilities. | Removed stale imports, clarified module descriptions, and made annotations refer to defining modules instead of incidental widget-module re-exports. Removed unused observer imports, including references to UI types. |
| The component widget module advertised a broad collection of imported helpers. | Restricted its explicit exports to component types and intentional compatibility class aliases. Tests now patch the controller that owns draft confirmation, rather than an unrelated import alias. |
| Existing import guards could miss imports in exception handlers and runtime branches beside type-only imports. | Added `tools/check_boundaries.py` and architecture regression tests, including relative, local and exception-handler imports. |
| Preview control imported the full workspace view implementation solely for annotations. | Moved that import into the type-checking branch. |

The image adoption regression tests still verify immediate reuse of the same Tk
image object, including nested equations and pruned photo caches. Changed source,
font, zoom, context or colors must still match the rendering key before reuse.

## Verified boundaries

- Core and settings have no runtime dependencies on application code, services,
  UI, Tk or ImageTk.
- Services have no runtime dependencies on application code, UI, Tk or ImageTk.
- Application modules remain GUI-free except for the explicitly designated
  `application/cli.py` bootstrap. Its conversion path remains lazy.
- The audited top-level import graph has no cycles. This check excludes deferred
  function imports and type-only imports; it does not claim the full dynamic
  dependency graph is acyclic.
- Settings and document models can still be constructed without loading Tk or UI
  modules, as checked in a fresh Python subprocess.
- Compatibility action imports preserve a single definition, and component
  widgets cannot directly manipulate the preview owner's photo fields.

The dependency checker inspects Python import statements, not arbitrary strings
passed to dynamic loaders. Runtime subprocess and GUI tests complement it.

## Remaining opportunities

| Priority | Area | Recommendation and reason for a separate change |
| --- | --- | --- |
| Medium | `ui/components/widgets.py` | Separate equation editing from block/argument editing. They share a file but have different rendering and editing lifecycles. Keep a small compatibility facade and update imports and tests together. The current module is manageable; a rushed split could disrupt recursive fragment initialization. |
| Medium | `application/documents.py` and `application/workspace.py` | Consider a small view-registration protocol instead of type-only references to concrete `DocumentView`. This is type coupling, not a runtime GUI dependency. The protocol should describe real ownership requirements rather than become an unstructured substitute for the current class. |
| Medium | `ui/preview/controller.py` | Replace remaining concrete draft checks and private editor collection access in settings-refresh paths with explicit preview-provider capabilities. Preserve nested preview traversal, pending work and cache lifetimes before changing those interfaces. |
| Medium | `ui/markdown/editor.py` | Extract local image loading, path resolution and thumbnail caching from source projection. Keep Tk image creation and destruction on the GUI thread. Asynchronous decoding would be a separate performance change. |
| Low | `ui/editor/text.py` and `ui/menus.py` | Further extraction may help, but choose coherent units such as projection mapping or menu interaction state. File length alone does not justify another indirection layer. |

The large `ApplicationAPI` is mostly explicit forwarding. It keeps the existing
application-facing interface stable while controllers own operations; removing
it would create broad call-site churn without a clear boundary improvement.

## Validation

- 843 backend/application/settings/platform tests passed; 2 platform-dependent
  checks were skipped.
- 151 GUI checks passed, covering ordinary editing, equations, figures, nested
  components, cleanup, split views, Markdown, PDF and controller boundaries.
- The package dependency check passed.
- 461 Python files passed indentation, documentation and signature checks.
- Strict type checks passed for 57 configured source files. Whole-GUI strict type
  checking is not claimed.

To repeat the structural checks:

```bash
python tools/check_boundaries.py
python tools/check_style.py
python tools/check_types.py
python -m pytest -q tests/application/test_architecture.py
```

## Follow-up implemented in 0.43.8

The first two recommendations above are now implemented. Component definitions
live in equation, blocks and arguments modules, with the previous widgets module
retained as a class-identity-preserving facade. Document registration uses a
single-capability RegisteredView protocol and generic registries. Preview display
uses a zoom-only capability; editing presentation uses explicit font, source-root
and sibling-draft interfaces. Component hosts use EditorContext rather than a
concrete DocumentView type. New static and runtime checks protect these boundaries.
The other recommendations remain separate follow-up work.
