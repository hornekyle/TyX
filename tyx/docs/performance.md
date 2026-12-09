# Editing performance

## Local edits

Ordinary prose edits, safe paragraph splits, blank-line insertion and Enter at the end of list items patch the source index and displayed text. Source positions are mapped through cached line starts rather than long Tk character walks. Local edits shift that mapping through the same incremental helper used by the gutter; unchanged source reuses its existing line table. Navigation constructs reference line tables only when a reference row needs a new line number. Reference rows update their line numbers after a split. Newlines that introduce syntax, split formatting or change list continuation membership use the conservative parser/layout path. Existing equation and figure widgets stay in place; editing surrounding prose does not rerender equations or figure bodies. Reference/outline positions move without rebuilding their trees or rereading includes. Syntax changes can require a full parse and projection update; decorations are deferred until typing pauses.

## Code editing

Code expressions, raw text and comments use a bounded reparse when their outer
boundary and navigation/folding structure remain stable. Stable quoted strings and raw tokens shift metadata without a fragment reparse. Changes to delimiters, labels, reference names or include/import paths
can require full indexing and layout. Declaration changes refresh dependent
previews after a 350 ms pause, including after undo/redo. Figure and custom-command
argument fields restart a 350 ms timer on every edit and share one code index
across their styling. Equation source styling and width-mode analysis run with
the existing 300 ms preview debounce.

## Formatting after typing

Document decorations (command/label colors, markup fonts, raw/comment styling,
headings and list margins) update after 350 ms without another edit. The timer
restarts on each edit, including idle turns between keystrokes. Text, canonical
syntax metadata, cursor mapping, undo and split-view text stay current immediately.
Initial loading and explicit view/font changes format immediately. Deferred
formatting uses the latest source without restoring an old cursor or selection;
closing a view cancels its pending callback.

Decorations live in a separate editor-formatting controller. Local code edits no
longer run a whole-document emphasis sweep on every key. The display character
list is patched in place, unused list-spacing images are pruned, and unchanged tab
titles skip the all-tabs update. The gutter jumps between logical lines instead
of walking every wrapped continuation. Quoted-token scanning uses a compiled
search for quote/escape boundaries instead of a Python loop over every character.

A synthetic 25-character typing burst inside a 15 KB string took about 45 ms
versus 331 ms before this pass on the development machine. This measures typing
and Tk event processing, excluding the deliberate quiet-period wait and the
subsequent single formatting pass. Raw-block typing in the same check improved
more modestly (about 63 ms to 56 ms). These are illustrative measurements, not
latency guarantees for every project or platform.

## Spell checking

Checks run in a background worker after 700 ms without typing. Ordinary edits check new or changed words, retaining unchanged words and squiggles even on the edited line. Splits, joins and syntax/URL eligibility changes update the affected words; loading, undo, bulk changes and dictionary changes can require a full pass. Turning spelling off cancels pending checks. Dictionary results use an 8,192-word LRU cache, preserving recent results when old entries are evicted instead of discarding the whole cache.

## Undo memory

Undo stores changed text rather than a full document copy per step. Nearby typing and deletions are grouped. Each document retains at most 4,096 undo steps and approximately 64 MiB of accounted history; the oldest steps are discarded first. An individual larger transaction is retained so the latest large replacement can still be undone. Continuous typing starts a new group when its history reaches the size limit. Undo and redo share the stored records, including across split views. History is not saved between launches.

## Preview and panel updates

Bursts of figure/command preview timers share one render-queue scan. Unchanged
preview settings reuse their request instead of resolving paths and hashing source
again. Preceding import contexts are shared between blocks and rebuilt after source
changes; their cache does not retain old parser indexes. Edge tabs reuse font
measurements on hover and skip unchanged paints. Cached preview diagnostics retain
at most 8,192 characters plus a truncation notice each; displayed errors stay short.

## Other retained data

Displayed equations and figures own their images so cache eviction cannot make them flash. Worker render results have an entry and byte limit; open views retain additional results they display. Closing views releases those pins. Source, saved baseline, parser indexes and each view's display projection also use memory proportional to document size. Build output is retained until the next build, so very large logs can consume memory.

Undo limits bound session growth; they do not make parsing large structural edits or displaying many open views constant-cost. For a persistent slowdown, note the document size, number of views, spelling state, build-log size and whether plain typing or syntax edits trigger it.

See [workspace topics](workspace/index.md) or [Contents](instructions.md).

## Startup

Dictionary discovery and Plasma configuration reads run concurrently with Tk
initialization. The workers import only independent service modules and read data;
Tk objects are created on the main thread. The selected Plasma palette is applied
before widgets are drawn, avoiding a delayed theme/font switch. Font-family
discovery is reused across tabs and Preferences. Fixed-width font checks are
loaded in small batches when the Fonts page is selected and cached per interpreter. The initial
document is projected once; preview process resources start only when required.
Command-line help does not initialize the graphical application.

The launcher displays a branded splash with a loading bar and current startup
stage. Before it appears, it chooses a fixed placement and shares that with the
editor. The main window is prepared around the same center, so the splash never
moves while loading. Its small
independent Tk process remains animated while editor imports
or document loading occupy the main process. It closes when the editor is ready,
without waiting for background equation previews or adding a minimum display time.
It is omitted for command-line help and repair operations.

## Switching Source view

Switching between raw source and folded components replaces the view directly,
without running a general text diff between different representations. Only the
chosen view updates; document indexes, includes, reference/outline trees and other
split views are retained. The same path is used by caption/body editors. Switching
still creates or removes folded widgets and applies syntax decorations; very large
documents have proportional widget/layout costs. Equation rendering remains in
the background and uses the existing bounded cache.

## Quality review

Equation context analysis reuses immutable declaration bindings and dependency
names across previews. This process-local cache retains at most eight contexts
of at most 65,536 characters each; larger contexts are analyzed without caching.
It retains no parser indexes or compiled results. Source edits select a different
cache key. Include, heading, figure, caption and numeric-prefix recognition match
against offsets in the original source rather than allocating a command body or
the remaining document to inspect a prefix.

The live build path uses append buffers and sends only new text to the output
panel. Replacing a log, starting another build and explicitly setting the complete
output remain supported. Logs and the reader queue are still uncapped; a very
verbose build can require substantial memory or delay the event loop while its
queue drains. See the [quality review](quality-review.md) for measurements and
follow-up priorities.


## Menu switching

Popup windows reuse their font pair across menus and retain at most 512 measured
strings (up to 2,048 characters each). A font change clears this cache. Row heights
use one font-metric lookup per render. Switching an already mapped menu no longer
forces `update_idletasks`, focus changes or a new global grab; initial posting still
waits for mapping before grabbing. This avoids running pending editor layout work
inside pointer-driven menu switching.

A synthetic 60-switch run on the test Xorg display measured about 4 ms median per
warm switch after these changes. This is an event-loop microbenchmark, not a promise
for every desktop; native KDE global-menu clients control their own rendering.


## Opening Preferences

Theme discovery lists registered and available theme packages without requiring
those packages. Only an explicitly chosen theme is loaded; saved selections are
loaded at startup. Package initialization cannot change the live theme simply
because Preferences opens.

The dialog fits its own geometry instead of scheduling a whole-application widget
sweep. Initial color swatches are populated without reapplying the complete sample
for every role, and equation previews start when the Colors page becomes visible.
The Fonts page checks fixed-width families in batches of eight; repeated checks
reuse the interpreter cache. Restart after installing fonts to refresh the font list.

A first-open profile on the test Xorg display dropped from approximately 0.22 s to
0.09 s, including an event-loop update. Installed fonts, theme packages and document
size vary across machines, so the regression tests check the avoided work rather
than impose a fixed timing threshold.


## Multiple views of one file

The canonical syntax index and rendering workers already belong to the document or
application. Split views now also reuse fragment layouts/indexes, composed emphasis
ranges, declaration context, immutable render requests and decoded Tk images.
PDF/image panes share a tile image at the same scale; Markdown panes share local
image thumbnails at the same target zoom. No extra PNG decode or Tk upload is needed
for a matching image already cached or visible in another pane.

Different render widths, scales, palettes or file generations keep distinct results.
Each pane still applies its own text tags, wrapping, canvas placements and cursor/
scroll state. Closing one pane does not close its sibling's backend. Source edits,
command changes, undo and viewer reloads invalidate the appropriate shared analysis
or pixels. Markdown thumbnail keys include mtime, ctime, size and inode.

The shared decoded-image LRU is bounded to 256 images/64 MiB estimated pixel data;
visible panes pin their own images and a weak registry permits reuse after LRU
eviction. Owner cleanup and Tk resource release run on the GUI thread. Snapshot
analysis and request caches each have a 2 MiB input budget (64 and 256 entries), not
an estimate of the entire parser object graph. Oversized inputs and evicted work can
be recomputed. Tests exercise actual PDF, SVG, raster, Markdown, equation and block
split views, reloads, draft independence and cache eviction.
