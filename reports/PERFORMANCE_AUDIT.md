# Code detection and typing — TyX 0.25.3

Code edits previously declined the incremental path, causing a complete parse,
projection and tag/navigation rebuild on every keystroke. Bounded expression and
literal reparsing now updates only the affected code, raw text or comment. It
checks the full source boundary first and compares folding/navigation ownership
against the prior index. Delimiter, include/import and structural metadata changes
retain the full path. Argument fields share one index and a cached line map per
idle update. Declaration-dependent previews refresh after a 350 ms pause and also
follow undo/redo; code typing does not discard existing preview widgets.

The recognizer previously handled `for` specially but stopped at the `if`, `while`
or `context` keyword and at the first group of chained calls. Content-boundary
scanning also mishandled embedded declarations with code strings containing a
closing bracket. Shared expression boundaries now cover those forms, statement
terminators and nested code/content/quoted regions. Guarded fallback also prevents
stale command/reference boundaries when typing onto an existing token. Code
ranges, rather than a separate whole-line regex, determine spelling eligibility.

The ten positive detection examples compile with native Typst. Regression tests
compare every index field after 3,250 randomized code/literal edits and check
complete code styling, following prose, incomplete/repaired delimiters, preserved
widgets, dependent preview refresh/undo and one index per argument-field update.

These unprofiled measurements include one keystroke and Tk idle layout in a
36,532-character, 908-line mixed document with 150 sections, declarations,
paragraphs, bullets and definitions, plus code/raw/comment/call examples. Spelling
was disabled and the window was 1100 × 900 in both versions. Each median uses five
runs after a warm-up, resetting the same source before each sample. Results are
specific to this document and environment.

| Edit location | 0.25.2 median | 0.25.3 median |
| --- | ---: | ---: |
| Declaration | 64.9 ms | 7.5 ms |
| Code block | 65.7 ms | 7.4 ms |
| Raw code | 69.9 ms | 7.4 ms |
| Comment | 69.8 ms | 7.3 ms |
| Call with content argument | 66.9 ms | 7.4 ms |

Language references: [Typst syntax](https://typst.app/docs/reference/syntax/)
and [scripting](https://typst.app/docs/reference/scripting/).

---

# Newline responsiveness — TyX 0.25.2

Enter previously declined the incremental prose path. Even an ordinary line split
rebuilt the parser index, display tokens, all list tags and navigation trees. The
largest measured cost was source-to-widget position lookup: each tag repeatedly
walked a long character range through Tk.

Position lookup now combines cached source line starts with each projection
segment's widget origin. Safe prose/blank-line insertions and Enter at the end of
a list item shift the index and patch the existing text. Folded widgets and list
spacers stay in place. Reference row line numbers move without rebuilding trees.
Unsafe splits that expose syntax, affect markup, or change list continuation
membership retain the full parser/layout path. Its position lookups also benefit
from the new mapping.

These are unprofiled measurements in this environment, including insertion and
Tk idle layout, on a 45,830-character / 750-line document: 150 labeled headings,
150 prose paragraphs, 150 bullets, 150 definitions and separating blank lines.
The editor viewport was 1100 × 900; spelling was disabled in both versions. Each
case starts from the same document and reports the median of five runs after
one warm-up. These figures describe the test document, not a timing guarantee.

| Enter location | 0.25.1 median | 0.25.2 median | Speedup |
| --- | ---: | ---: | ---: |
| Within prose | 290.0 ms | 7.7 ms | 37.9× |
| On a blank line | 307.0 ms | 7.3 ms | 41.8× |
| End of a bullet | 276.7 ms | 7.3 ms | 38.0× |
| End of a definition | 261.8 ms | 7.8 ms | 33.7× |

Validation covers equivalence to a fresh parser after inserting a newline at
every offset in twelve representative sources, repeated blank lines and list
splits, Unicode/non-BMP text, multiline folded components, navigation line
numbers, split views with different source modes, preserved preview identities,
list spacer/margin retention, and ordinary paragraph typing after a list break.

---

# Performance inventory — 0.20.8

## Fixed

| Finding | Effect | Change |
| --- | --- | --- |
| Unbounded complete-document undo snapshots | Retained memory grew with document size × history boundaries, risking memory pressure in long sessions | Reversible changed-text records; grouped keystrokes coalesce in limited-size chunks; oldest history is discarded above 4,096 steps or approximately 64 MiB of accounted storage |
| Repeated source concatenation in compound edits | Indenting or replacing many matches repeatedly copied the document | Validate and splice non-overlapping edits in one pass; the transaction remains one undo step |
| Rebinding equation-error hover callbacks | Repeated failed renders retained obsolete Tcl callbacks and captured messages until widget destruction | Register one callback per widget and update its current error text |
| Applying unchanged preferences restarted services and rebuilt UI state | Avoidable spelling checks, menu rebuilds, theme notifications and decoration updates | Compare settings and apply only affected subsystems |
| Unlimited native undo steps in staged equation/argument fields | A draft kept open for a long session could accumulate its own history | Limit local Tk undo to 4,096 steps |

A single oversized source transaction remains undoable even when its record exceeds
the document history byte budget. Grouped typing starts another step before it
exceeds that budget. Undo and redo move the same records between stacks. Metadata
and record sizes are accounted conservatively; this limit is not a process-RSS cap.

## Measurements

A 64,000-character document received 1,200 separate one-character replacement
transactions at a fixed position. Version 0.20.7 retained 76,849,200 bytes in undo
snapshot strings alone. Version 0.20.8 accounts 744,000 bytes for its complete undo
records, with 2,400 changed characters. This is over 99% less retained history
storage for this workload. It does not predict the same reduction for bulk edits.

A separate 20,000-transaction run stayed at 4,096 steps and 2,539,520 accounted
bytes after reaching the cap. Consecutive 5,000-edit batches took 44.11, 37.50,
37.82 and 38.22 ms in the source model on this test machine. These isolate undo
bookkeeping and source splicing; they are not GUI latency measurements.

A GUI stress test performs 1,000 edits with independent undo boundaries and checks
that the equation widget/image, editor callbacks, text marks and tag names remain
stable. Randomized undo tests cover grouped and compound edits, Unicode, adjacent
deletions, redo branches, cursor/rename metadata and history limits. Existing GUI
tests exercise spelling, folding, split views, themes, includes, merges and builds.

## Reviewed and retained

- Rendering uses a bounded thread pool inside one background process (updated in 0.22.0). Native font data is reused across previews. Its worker cache is bounded by 128
  entries and 64 MiB of PNG bytes, retaining a newest oversized result for
  delivery. Open views separately pin displayed results and Tk images. These
  pins prevent equation flicker and are released when views disappear.
- Literal include documents use an LRU cache capped at 256 files; it is a file
  count limit rather than a byte limit. Very large projects can retain sizeable
  source/index data even without an edit-history leak.
- Plain typing uses incremental parsing/projection and changed-word spelling.
  Structural edits still rebuild indexes/decorations and diff display tokens.
  Their cost depends on document size and component count.
- The render poll still scans live cards to deliver results and prune unused
  images. Its cost depends on open views/equations, not accumulated edits.
- Build output is retained until the next build, and growing string/prefix work
  can become expensive for unusually large logs. It is not run on every edit.
- Multiple views retain separate display projections. Source, saved baseline,
  the latest edit and indexes also retain document-sized state. This is bounded
  by current documents/views, rather than undo count.

The snapshot leak is a concrete long-session growth defect. Without a trace from
the affected desktop, it cannot establish that every observed slowdown has the
same cause. The remaining size-dependent work above is documented rather than
changed speculatively in ways that could recreate rendering flicker or discard
useful build output.

## Word-level spelling — 0.20.9

Ordinary edits invalidate only new or changed words, including fragments produced
by splitting or joining a word. Existing same-line results and squiggle objects
are retained. URL/email eligibility is compared in local token context; Typst
prose eligibility still comes from the source index. No extra full-document word
cache or per-correct-word Tk marks are added. Whitespace-only edits that preserve
words avoid dictionary calls. Initial checks, undo/bulk edits and dictionary
changes can still need a full spelling pass.

## Startup — 0.20.10

Two bounded startup workers import independent spelling/Plasma modules and read
native dictionary/configuration data while the GUI module and Tk initialize.
Workers never create Tk objects. The main thread consumes the results before
building dependent controls, preserving the selected palette/font on first draw.
The launcher starts those tasks before importing the large application module.

The initial view is projected once. Installed font families are enumerated once
per Tk interpreter and refreshed when Preferences opens; each font role is
resolved once per font refresh. Rendering process resources are created only for
the first equation. File dialogs load on use, optional global-menu asyncio code
loads on integration, and help/repair modes avoid importing the GUI altogether.

In seven interleaved fresh-process launches per version with fresh preferences on
the same virtual X display, median blank-editor readiness was 379.06 ms in 0.20.9
and 334.23 ms in 0.20.10 (about 12% less). The measurement harness imports Tkinter
before timing so it can instrument the first mainloop; the timer covers archive
execution, application construction, event processing and a first text insertion.
It excludes Python/Tkinter import overhead and shutdown. This is a local,
filesystem-cache-warm benchmark, not a prediction of cold startup or large-project
loading on another device. Parallel work overlaps I/O; Python source compilation
and Tk widget construction still contribute to startup time.

## Startup feedback — 0.20.11

A temporary independent Tk process displays the logo, startup stages and an
animated loading bar while editor initialization runs. It adds a short-lived
process rather than a second Tk interpreter/event loop in the editor. Parent
pipe closure dismisses it on success or failure; a background reaper prevents
leftover workers without delaying editor readiness. No minimum display time is
imposed. The startup timings above describe 0.20.10, before this feedback window.

## Source view switching — 0.20.13

The projection used a general character-level diff between raw source and a
sequence in which equations/figures were replaced by placeholder tokens. Repeated
prose and equations triggered quadratic matching work although the desired change
was already known: replace one view representation with the other.

Source-mode transitions now replace the view directly and skip source/token
matching, old-token reconstruction and obsolete offset calculation. Ordinary
edits retain the previous incremental path and preserve untouched equation widgets.
Toggling projects only the chosen document/fragment view; it does not rerun the
include graph, repopulate reference/outline trees or project sibling split views.
No additional view, source-snapshot or image caches were introduced.

In a local cProfile run with 35 repetitive equations, four source/folded switches
previously took 0.594, 0.571, 0.632 and 0.598 seconds. The initial fix measured
0.013, 0.022, 0.011 and 0.026 seconds. A larger 180-equation case took about 75
seconds just to enter Source view before the fix; the final implementation measured
0.050, 0.050, 0.038 and 0.057 seconds for four switches. The larger old run was
stopped after its first switch. These figures include profiling overhead and Tk
event processing, with spelling and equation job submission disabled to isolate
projection costs. They are diagnostic measurements, not timing guarantees.

Regression checks prohibit calling the diff/parser/navigation rebuild during a
mode-only toggle and verify unchanged source/index/revision, Unicode mapping,
source edits and undo/redo, recursive body editors and sibling-view preservation.
Widget creation, syntax styling and background preview delivery still have their
normal document-size costs.
