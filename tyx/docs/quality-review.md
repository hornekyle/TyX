# Quality review: TyX 0.51.0

Review date: December 6, 2026. Compared with TyX 0.50.1.

## Structure and editing triggers

| Area | Finding | Change |
| --- | --- | --- |
| Module ownership | Source projection also owned duplicated whole-document/local decoration code. | Move display-only formatting into `ui.editor.formatting`; keep immediate projection and core indexing separate. |
| Code/string typing | Stable literal contents repeatedly reparsed fragments; quoted text was scanned character by character. | Shift safe literal metadata and use a compiled quote/escape search. Delimiter/content-boundary edits retain conservative parsing. |
| Formatting | Idle callbacks can run between every keystroke; local code styling swept all emphasis spans. | Restart a 350 ms document/argument formatting timer. Equation formatting shares its 300 ms preview timer. |
| Gutter | Every wrapped display line was inspected to skip its repeated number. | Jump to the next logical line directly. |
| Allocation | Every local edit copied the display character list through slices and concatenation. | Patch the existing list in place. |
| Image retention | Historical list spacer widths remained cached after being removed from the view. | Prune unused widths after projection and release remaining images at editor teardown. |
| Titles | Every key visited all tabs and view tooltips even when the visible dirty state was unchanged. | Compare the edited document's title first. |
| Checks | Some old GUI assertions assumed white equation backgrounds or the old color-tree columns. | Check the current configured colors and tree labels; timing checks explicitly wait for the quiet period. |

Core/runtime module-boundary, signature/type and style checks cover the changes.
The broad GUI sweep also restored tab-indented table insertion and icons on build
configuration buttons. Help-link validation now excludes literal code examples,
and the tall-editor scrolling fixture contains genuinely tall content.

Regression checks compare optimized literal edits against complete parser metadata,
exercise actual Tk idle turns during typing, and verify current selection, split
views, timer cancellation and dirty-title updates. Performance measurements and
behavior details are in [editing performance](performance.md).

## Remaining points needing attention

- Structural delimiter edits still rebuild syntax/component ownership immediately
  to keep cursor mapping, folding and navigation correct. Very large structural
  changes can therefore remain expensive; display decoration alone is debounced.
  Nonliteral code edits also retain bounded reparsing of their enclosing
  expression, so very large code blocks need further parser profiling.
- Component autosizing and include/project refreshes still have legitimate layout
  and dependency triggers. They are candidates for profiling with a representative
  large document; this pass does not claim they are unnecessary in every case.
- Build output remains retained until the next build. A very verbose, long-running
  build can consume substantial memory; bounding logs would change how much output
  users can review and needs an explicit retention policy.
- Declaration edits still scan open preview sessions after their quiet period.
  Project/dependency-scoped refreshes may help many-tab workloads; this needs
  dependency-aware profiling rather than suppressing required previews.

---

# Quality review: TyX 0.38.0

Review date: December 4, 2026. Compared with TyX 0.37.1.

## Changes made

| Area | Finding | Correction |
| --- | --- | --- |
| Editor mapping | Every segment-map refresh rescanned the source for newlines, including ordinary typing. | Reuse unchanged line tables and apply single edits through the gutter's existing incremental helper. Structural/bulk changes retain the full rebuild fallback. |
| Navigation | Newlines built a complete line table even when there were no reference rows to update. | Build the table only when a reference row actually needs it. |
| Recognition | Includes copied command bodies; headings, figures and numeric expressions copied source suffixes to match short prefixes. | Compiled expressions match the original string at explicit offsets. Figure captions and figure/table classification also use bounded matches. |
| Equation context | Every equation reparsed shared declarations and rescanned dependency names. | Reuse immutable analysis in an eight-entry LRU cache; contexts exceeding 65,536 characters bypass it. No parser index is retained. |
| Spelling | Exceeding 8,192 words discarded every cached dictionary result, with another expensive round of checks afterward. | Evict the least recently used words as entries arrive, keeping the cache bounded during large requests. Deduplicate words in source order. |
| Build output | Each polling update grew a complete log string and compared its prefix in the output panel. | Buffer log appends and send only the new suffix to Tk. Complete replacement and new-build behavior remain supported. |

Duplicate imports were also removed. The review preserved document source,
undo, selection behavior, preview isolation, and existing render-cache limits.

## Measurements

Synthetic Python-only comparisons on the same Linux/Python 3.12 environment,
using the median of three runs against the previous release:

| Workload | 0.37.1 | 0.38.0 | Improvement |
| --- | ---: | ---: | ---: |
| Select context for 300 equations sharing 30 declarations, with a cold analysis cache at the start of each run | 86.5 ms | 3.46 ms | About 25× |
| Stream 2,000 build-log chunks of 2,048 characters, retaining the complete 4.1 MB log, excluding Tk painting | 233 ms | 53.9 ms | About 4.3× |
| Recognize 1,000 leading-decimal numeric expressions in a 2.24-million-character source | 51.5 ms | 0.654 ms | About 79× |

For the numeric workload, Python-traced transient peak allocation fell from
2,245,398 bytes to 1,358 bytes. These are isolated-workload measurements, not
claims of equivalent improvements in total typing, native compilation, GUI
painting, or process memory. Native Typst compilation may dominate equation time.

## Areas requiring particular attention

1. **Very verbose build processes.** `services/build.py` has an unbounded reader
   queue and drains it without a per-poll budget. The controller, panel and Tk
   retain the complete log. Appending is cheaper now, but sustained output can
   still consume memory or monopolize an event-loop turn. A durable log file,
   bounded visible tail and budgeted delivery would address this without silently
   losing output. Completion must remain after all queued text is delivered.
2. **Many folded components and split views.** `ui/preview/controller.py` walks
   live sessions and bindings during polling, even when most previews are
   unchanged. Visible widgets also pin results and decoded Tk images beyond the
   renderer's bounded cache. Large projects need profiling with thousands of
   components and several views before introducing dirty-binding queues or
   viewport-based widget creation; both changes affect lifetime and geometry.
3. **Large structural edits.** Delimiter edits, undo/bulk changes and some code
   changes still require full parsing, projections or navigation rebuilding on
   the Tk thread. Source strings and line/segment offset tables also have costs
   proportional to document size. The local fast paths are improved, but this
   is not a fully incremental parser or text-buffer design. Profile realistic
   large files before changing these correctness-sensitive boundaries.
4. **Uninterruptible native rendering.** Renderer shutdown waits for the active
   worker process; an unusually slow native compilation can delay application
   closure. A generation discard prevents stale results from being displayed,
   but does not interrupt compilation. Safe process termination and restart
   need lifecycle and cross-platform testing before imposing hard timeouts.

## Validation

Backend and GUI regression suites cover parsing, includes, figures, navigation,
spelling, rendering, local edits, undo, selections, multiple views, build streaming,
preferences and preview lifetimes. Added checks guard against suffix allocation,
verify bounded cache eviction and reuse, and ensure streamed logs append without
replacing the complete panel contents. The existing no-full-scan typing test also
exposed the editor-mapping and unnecessary navigation scans fixed in this release.

Type and tab/docstring checks are run before packaging. GUI tests use an X server;
Windows and Wayland sessions were not available for this pass.
