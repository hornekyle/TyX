# TyX architecture

TyX separates document state, editing views, background services and desktop
integration. The application remains source preserving and uses the existing
Tk event loop and native Typst worker implementation.

| Package | Responsibility |
| --- | --- |
| `core` | Documents, undo, syntax, lexical scanning, source spans, merge, navigation and text analysis |
| `application` | Shared document sessions, workspace membership, startup and CLI bootstrap |
| `services` | Rendering, compilation, builds, spelling and file observation |
| `settings` | Typed settings groups, action/shortcut metadata, defaults, validation, migrations and atomic JSON storage |
| `platform` | Installation, native windows, desktop discovery and optional D-Bus integration |
| `ui` | Widgets, per-view editing, preview presentation, dialogs, panels, themes and controllers |

## Ownership

`Document` owns source and undo. `DocumentSession` owns one open document and
its shared zoom, project entry, external-change state and attached-view registry.
`DocumentWorkspace` owns open-session membership and active document/view state.
Neither constructs Tk widgets.

`DocumentView` owns one pane's editor, selection, draft, source mode and preview
registrations. Split panes attach to the same session and share a
`DocumentPresentation` for fonts and document identity. Each pane has its own
`EditorController`. Fragment editors and read-only previews also own independent
editing controllers through the typed `EditorContext` interface.

`Application` assembles the GUI and owns the event loop and lifecycle.
`ApplicationAPI` keeps the established application-facing methods as thin
forwarders. Controllers own their subsystem state and operations:

- `WorkspaceController`: document and pane lifecycle.
- `FileController`: file actions, recent files and external-file review.
- `ReferenceController`: project indexing, references, issues and delayed refresh.
- `AppearanceController`: fonts, colors, zoom and preference application.
- `BuildController`: configuration selection, build runners, output and generated PDF ownership.
- `PreviewController`: render scheduling, pinned results, Tk images and cache retention.
- `MainWindowLayout`: main-window construction.

Controllers shut down through the application lifecycle. GUI updates and Tk
images stay on the main thread. Rendering, compilation and disk scanning retain
their background service boundaries and existing thread configuration.

## Dependencies and explicit interfaces

`core`, `settings` and `services` have no runtime dependency on Tk or `ui`.
Type-only imports may refer to UI protocols without loading widgets. The CLI is
an explicit bootstrap boundary and loads the GUI only when launching it.
Backend import boundaries and GUI-free settings construction have regression tests.

Lexical scanning and `Span`/`Target` records sit below recognizers. Figure,
command and list recognizers share balanced-group helpers; `syntax.Index`
coordinates them. Prose extraction is independent of the spelling worker.
Three-way merge logic is independent of file observation and GUI delivery.

`PreviewBinding` explicitly associates a target, cache key, completion state,
request and optional result sink. Queueing reads these registrations instead of
private editor widget collections. Layout invalidation, readiness and gutter
font refresh are explicit editor-host capabilities; read-only previews implement
them without pretending to have an editable gutter.

## Settings

`SettingsSnapshot` contains appearance, editing, build, workspace and spelling
records. Dialogs and controllers update selected groups with `Preferences.update`.
Validation normalizes the complete snapshot before `ConfigurationStore` stages and selectively
replaces JSON. In-memory values change only after the write succeeds.
`migrate_settings` handles legacy representations separately from widgets.
Existing settings files and the legacy `Preferences.save` interface remain usable.
`settings.build_configurations` validates named build records and migrates legacy
flat settings to Default. The active profile mirrors compatibility fields; flat
writes update that profile. Preferences edits remain local until atomic Apply.
Toolbar and menu selectors share one selection variable without rebuilding the
rest of the main-window UI.

## Compatibility and development

All implementation imports use canonical package paths. The isolated `_compat`
directory resolves old paths such as `tyx.document` to the actual canonical
module, preserving object and monkeypatch identity without duplicate execution.
The zipapp, installer and subprocess resource roots account for the nested layout.

Tests mirror the package structure. `tools/check_types.py` audits annotations
throughout the project and runs strict mypy on the configured backend modules.
`tools/check_style.py` audits tabs and NumPy documentation. Dynamic Tk integration
has runtime tests and complete signatures; whole-GUI strict checking is not claimed.

## Native LyX import and inspection

`core.lyx` owns immutable source records and the pure byte parser. It retains
original input and decompressed source, with character offsets and one-based
line numbers. Its iterative tree construction and traversal support deep nesting.
Opaque header and formula payloads are not interpreted as structural markers.
`services.lyx` reads bounded input and never resolves external dependencies.
Its explicit `write_lyx_import` operation protects the original, converts first,
then atomically replaces a requested UTF-8 output file.
`application.lyx_inspection` produces human and JSON reports. The CLI dispatches
inspection and `--import ... --output ...` before GUI imports. `core.lyx.importer` converts basic structures to
Typst using an iterative traversal; it does not execute TeX or generate custom environment
function definitions. `services.lyx.import_lyx_file` joins bounded reading to pure
conversion. `FileController` opens the result as a dirty document without a disk
path. `DocumentSession.import_source` supplies the initial asset folder and save
suggestion, and protects the original from being used as the save destination.
The source directory is not treated as a Typst project entry. Saving produces
ordinary Typst; there is no LyX writer or round-trip editing mode.

Import comments filter known inset display/default properties using metadata
node boundaries. Image comments contain only unmapped properties, while table
comments summarize unfamiliar attributes without repeating cell data. Merged cells
are flattened to ordinary grid cells with an informational finding.
Text and opaque math are excluded from setting filtering. The inspection parser,
source offsets and original input remain unchanged.

## Math translation

`core.lyx.math_translation` provides a bounded tokenizer, declarative macro
reader/expander, structural parser and `MathTranslation` result. It reads the
existing bundled Unicode table without importing widgets or a compiler. Source
errors produce an empty live-code result and diagnostics; no partial equation
is substituted. Import copies that complete original equation into a comment.
Macros from native body math declarations are applied in source order;
headers, preambles, front matter and ignored/commented insets do not contribute
active definitions. Import traverses the body and prunes front matter subtrees
before conversion, avoiding discarded-content diagnostics. No TeX
engine, package loading, filesystem traversal or command execution occurs.

`lexing.math_end` skips injected code and content when locating dollar closers.
The syntax index, content-group scanner, code expression bounds and argument
splitter share it, so native boxes and text containing math stay in one outer
equation instead of being split at inner dollar delimiters.

## Table import

The LyX converter emits four editable declarations (`widths`, `alignment`,
`header`, `contents`) and a native `table` call. The first row supplies the
semantic header; remaining cells are spread from a flat tuple with source row
boundaries retained. First-column and remaining-column defaults are independent
of native styling. Cells retain the ordinary text/math conversion path. Grid
normalization pads short rows or widens inconsistent declarations without
truncating content. Multiline cell delimiters protect nested source and comments.

## Float ownership and equation settings

The importer preassigns native Float/Wrap captions and semantic label insets to
their nearest owning float, with adjacent labels taking precedence. Extraction
omits those nodes from ordinary paragraph flow, preventing caption duplication
and nested-float ownership mistakes. Every float emits the canonical editable
figure form with a caption field, trailing body and optional label. Unknown
float types share this path; native layout options are not emitted.

The math parser consumes equation-only settings as non-content, including when
between an atom and its scripts. Output is ordinary inline/display math with
semantic labels. Labeled alignment rows retain separate label targets; local
number/tag state is not represented in the parser records or generated code.

Native Note wrappers emit `#note()[body]` without a generated definition.
Contents follow the ordinary conversion path, retaining nested figures and
math. The iterative math prepass restores macro context on leaving each Note,
so local definitions stay within their environment. External TikZ assets use
SVG companion paths with an explicit diagnostic and the original asset path
retained. Native reference insets share the semantic label validator.

Native labels outside floats and standalone raw LaTeX label/reference commands
share semantic conversion and validation. Float ownership also recognizes raw
label insets, relocating them to the canonical trailing figure label. The math
translator uses the same label-name validator as the document index. Imported
references use native `@label` syntax throughout, including math; an empty
comment separates a reference from adjacent text when needed. The syntax index
recognizes native references inside math while skipping opaque strings/comments.
Numbering and reference formatting remain the document's concern.


## PythonTeX and custom wrapper import

`core.lyx.pythontex` encodes the pass-through declarations of the custom module.
Its iterative literal decoding separates code chunks from embedded inset nodes;
code and session text preserve native paragraph/newline/backslash semantics.
Block raw fences avoid backtick collisions; inline raw uses backtick markup.
Inline text containing backticks uses a longer inline fence or an explicit
inline raw call when markup cannot represent it exactly.
The importer marks literal nodes to bypass prose escaping, math translation and
float-label extraction, while nested content-bearing insets retain ordinary
conversion. Python is not evaluated and no wrapper implementation is generated.

Structured unknown insets share the custom environment path. Unmapped payload
properties remain compact comments without repeating child source. Math
preparation traverses these wrappers so nested equations are translated. Custom
argument ownership includes direct arguments and plain body paragraphs, not
arguments belonging to nested custom layouts. Both native and generated nesting
use iterative traversal.

PythonTeX name resolution uses a case-folded lookup with canonical module output
names. A bounded balanced-group reader also accepts standalone raw ERT PythonTeX
commands and complete environments, including explicit optional sessions. It does
not reinterpret arbitrary ERT content or change case for unrelated custom calls.


## Tab order, word navigation and symbol completion

`DocumentWorkspace.move` changes document membership order without rebuilding
views. The workspace controller mirrors tab drags into the model and notebook;
close hit areas and a small movement threshold distinguish closing/clicking from
reordering. Keyboard tab switching reads the same document order.

`core.word_navigation` provides shared Unicode word starts. WritingText maps
those offsets through its projection and preserves folded component boundaries.
Plain text drafts use an explicit Tk movement adapter, independent of platform
virtual event mappings. Selection uses the existing anchor in either editor.

Writable document/fragment editors and argument fields share LatexCompletion
with equation drafts. Source-backed prefix lookup respects folded components.
Both label and LaTeX completion bindtags precede the shortcut manager so popup
acceptance wins over indentation, while keypad Enter normalization stays first.


## Selection editing

The shortcut manager dispatches paste directly and installs the same virtual
paste handler on ordinary editable text/entry fields. Projected editors retain
their source-based clipboard operations; plain drafts explicitly replace their
selection instead of depending on platform Tk paste behavior. Configurable
selection wrapping uses validated pairs in EditingSettings. Projected selections
retain complete folded component source and plain fields retain native undo.
Installation dependency discovery lives in `platform/dependencies.py`. A bounded
subprocess probes the selected interpreter's imports and package metadata; missing
or unusual versions are advisory. `platform/maintenance.py` constructs read-only
install/uninstall plans with file signatures, registry values and explicit work
items. Writers validate reviewed file signatures before committing. Uninstall
removes only owned files/registrations and exact TyX association tokens, leaving
Python packages, documents and other handlers alone. Tk dialogs scan and commit
on workers, reject stale scans and keep all widget work on the UI thread.

`settings/transfer.py` owns bounded color JSON, categorized settings ZIP validation
and atomic exports.
`ui/dialogs/settings_transfer.py` stages imported form values and workspace state
until Preferences Apply; Cancel performs no write. Complete exports serialize the
saved snapshot, while palette exports capture current draft colors. Removing
preferences during uninstall suspends autosaving until an explicit Apply or
reinstallation, preventing the running instance from recreating them.

Equation preview containers share explicit inline/display background and border
roles. Image requests select the matching background; color changes requeue
images only for background/foreground changes. Border updates recolor existing
containers. Legacy palettes seed the display background from the saved equation
background while preserving explicit new role values.

Color categories enumerate every palette role once. The preferences example is
an isolated read-only Text projection with palette-tagged examples and embedded
equation/inline-element surfaces. Its equation requests join the preview
controller's auxiliary request registry, preserving shared worker queue behavior
and avoiding UI-thread compilation. Closing the dialog unregisters requests,
cancels its timer and releases its own image references.


## Read-only PDF views

`PdfView` participates in the existing `DocumentSession` and workspace lifecycle.
Its immutable, empty source adapter supplies the common identity/navigation
interface; PDF bytes never enter the Typst parser or text editor. Only its
`PdfPane` canvas is displayed and focused. The document model rejects edits and
saves, with matching file-action, menu and shortcut guards. The workspace factory
constructs the owner's view class when splitting a PDF.

`core.pdf_layout` computes fit geometry and adaptive horizontal rows without Tk.
`services.pdf.PdfService` owns one spawned MuPDF process per PDF session. Stable
byte snapshots allow atomic rebuilds without keeping the source file open.
Metadata scans and visible tile jobs share one serialized queue. Replacing the
snapshot increments its generation and clears tile results. Failed reloads keep
the previous valid snapshot and retry. The PNG cache has entry and byte limits;
view-local Tk images cover only visible tiles and avoid re-requesting images
already owned by a pane. Closing a pane cancels its timers and requests; closing
the document or application releases the shared process.


PDF numeric zoom reuses the editor's ten-percent normalizer with PDF-specific
bounds. Each pane owns its Ctrl+wheel accumulator and debounce timer. During a
wheel gesture the canvas draws page boxes and clears only that pane's tile
requests; the shared service can continue scanning and serving other panes.
After the quiet interval, the pane requests tiles only at the final scale.
Closing the pane cancels the debounce alongside its other scheduled callbacks.


## View types and the common pane toolbar

`application.file_types` declares the existing Typst, LyX-import and PDF routes
and builds the Open dialog filters from the same catalog. It defines the
`ViewerBackend` reload/close protocol without importing UI code. A session owns
its file-type key and optional backend. Backend lifetime and refresh are generic;
the old session `pdf` accessor is retained only as a compatibility alias.

`ui.workspace.factory.create_view` lazily resolves explicitly registered view
classes for new and split panes. Typst, Markdown and PDF views are registered; LyX
continues to import into a Typst session. Unknown view keys are rejected rather
than silently selecting a renderer. Existing text-file fallback behavior is
unchanged; the Markdown route selects its own document and editor implementation.

`DocumentView.attach_view` owns the frame and shared header, then invokes
`create_view_content` and `create_view_controls`. The latter receives the header's
type-control slot. The shared identity, splitting, swapping and closing controls
stay on the right. `ViewControlSlot` provides horizontal overflow in the same row,
so future control sets need not implement their own wrapping or clipping policy.
Ordinary Typst views leave the type-control slot empty. PDF controls live in that
slot rather than in the PDF page body. A PDF pane destroys its externally parented
controls along with its timers, preventing orphan callbacks when views close.

Views can handle `set_view_zoom` and use `refresh_view` without PDF branches in
the appearance and preview controllers. The existing empty, immutable source
adapter for PDF workspace services remains in place. This is an extension seam,
not a plugin loader or a new file implementation: another viewer still requires
an explicit file descriptor, open handler/backend and registered view class.


## Markdown documents and views

`MarkdownDocument` reuses the source, byte-preserving file I/O, undo and disk
baseline model while overriding the `build_index` hook. Typst incremental parsing
runs only for Typst documents. `MarkdownIndex` exposes the common navigation and
prose interfaces, with Markdown-specific source spans and no Typst commands,
labels, equations or folded components. Heading metadata allows the same outline
builder to handle ATX and Setext headings. Shared font composition can preserve
Markdown's nested emphasis without changing Typst's toggle semantics.

`MarkdownView` selects `MarkdownText` through the editor-type hook and supplies
a per-pane Source view toggle shared with Typst. Heading/table insertion is
view-dispatched. View capabilities keep Typst insertion controls out
of Markdown views while retaining editing, outline navigation and generic build
commands. Sessions supply format-aware names and default save extensions.

`MarkdownText` uses the existing mutation proxy, source mapping, clipboard,
selection, navigation, spell overlays and gutter. It patches local edits directly
and coalesces Markdown analysis/decoration and outline refresh after a quiet
interval. It never constructs a Typst view projection or passes Markdown to the
Typst renderer. Plain-source mapping keeps Unicode offsets, split views and
undoable disk reloads consistent across editor types.

Markdown image destinations are indexed alongside links (inline and reference forms).
The editor embeds view-only image/error windows after the source syntax and splits
its source/widget mapping around those zero-source windows. Pillow thumbnails are
retained per live editor by local path, file stat and zoom, and cached images stay
visible while ordinary prose edits wait for the debounced syntax scan.

Split layout restoration waits for allocated container geometry and applies
saved ratios one tree level per idle callback. Pending subtrees retain their
saved ratios across rapid workspace edits, and Configure events resume layouts
that were built while hidden. Unchanged dividers are not reset to equal sizes.

Active pane headers receive derived ttk styles using the palette light variant
of the document identity color. Original widget styles are restored on focus
changes. The scroll-slot canvas has an explicit theme-surface background override
so automatic theme refresh preserves the active tint. Editor palettes and
entry-field colors remain independent of pane toolbar styling.

Shared equation-border and label-entry styles are prepared before editor widgets
are constructed, and refreshed only when the active theme or palette requires
new values. Equation layout adjusts geometry without reapplying shared styles;
switching inline/display mode updates the relevant palette roles explicitly.
Theme-surface handlers ignore ThemeChanged events belonging to newly created
child widgets. KDE geometry traversal runs for actual theme switches and explicit
desktop font/palette updates, rather than every local ttk style notification.
Regression checks open equations, figures and nested equation editors under TyX
and KDE Plasma, requiring no global scan or style mutation during construction
and repeated layout passes.

Equation drafts adopt a matching cached Result synchronously on construction.
A matching live preview label can lend its owned PhotoImage even if the global
photo cache was pruned; the new label registers its own destruction cleanup.
No initial preview timer or render-queue traversal is needed for a warm equation.
Ready drafts are omitted from render requests. Edits invalidate the requested key
while keeping the displayed Result and image pinned across the debounce window.
A request_preview call cancels its pending timer and synchronizes Modified events
before reusing one source Index for highlighting, width mode and validation.
Identical preview deliveries do not emit EquationPreviewChanged. Layout updates
skip unchanged wrapping and packing options.

Remaining performance questions, deliberately unchanged: PreviewController.poll
still traverses all live previews to maintain result/image lifetimes; the cost
may warrant incremental registration in very large documents. AutoFitText's
notify/measure cycle and Application.reveal_widget's update_idletasks can perform
multiple nested layout passes, but they also maintain wrapped editor sizing and
caret visibility. Their callbacks need targeted profiling before removal.

## Boundary review and maintenance

Action names and shortcut defaults are defined in `settings.action_catalog`.
`application.actions` and the older `tyx.actions` path resolve to that same module
for compatibility; settings no longer imports application policy. Preview image
adoption and release are owned by `PreviewController`, exposed through the
application facade. Equation widgets manage draft state and request presentation
through those methods rather than writing private photo ownership attributes.
Component imports use defining modules; incidental helper re-exports and stale
imports have been removed from the widget, fragment, controller and observer files.

Run `python tools/check_boundaries.py` to check runtime imports throughout core,
settings, services and application, including imports inside functions, exception
handlers and runtime else branches. Type-only branches and the explicit CLI GUI
bootstrap are handled separately. Core/settings cannot depend on application or
services; services cannot depend on application; none may load UI or Tk. Ordinary
application modules may use services, but GUI loading belongs to CLI bootstrap.
The architecture tests also protect legacy action identity and preview ownership.
See `ARCHITECTURE_REVIEW.md` for the review scope and remaining opportunities.

## Component modules and view capabilities

| Module | Responsibility |
| --- | --- |
| `ui.components.equation` | Equation source drafts, analysis, debouncing and preview requests |
| `ui.components.blocks` | Recursive figure/custom-command staging and commit lifecycle |
| `ui.components.arguments` | Shared raw-code argument fields, highlighting, navigation and cleanup |
| `ui.components.fragments` | Editor-host sessions scoped to caption/body documents |
| `ui.components.widgets` | Compatibility re-exports of the original component classes |

Production imports use defining component modules; the old facade preserves
class identity, including through `tyx.components`. Deferred imports remain at
recursive construction points, and the capability definitions load no concrete
component or view implementations at runtime. Argument highlighting callbacks
are cancelled by the argument editor that owns them.

`application.view_contracts.RegisteredView` exposes only a session identity token.
`DocumentSession[ViewT]` and `DocumentWorkspace[ViewT]` preserve the concrete
registered type without importing any UI class, even for annotations. The GUI
selects `DocumentView` as its type parameter at its construction boundary.
`ui.preview.contracts.PreviewView` supplies only zoom. Preview resource methods
accept that capability rather than the full document view implementation.
`ui.editor.contracts.EditorView` supplies fonts, scale, source root and a sibling
draft group; it composes smaller draft-presence and preview-scale interfaces.
`EditorContext` describes the existing pane/fragment editing operations and is
re-exported at the old editing-module path for compatibility. Component widgets
accept this host contract instead of a concrete pane/fragment union and signal
layout invalidation without reaching into a pane's gutter.

Static conformance checks verify that real panes implement the registration,
preview and editing presentation capabilities and that generic registries retain
the original view type. Architecture tests guard model independence from UI
imports and prevent implementation code from depending on the compatibility
component facade. Runtime tests protect image reuse, recursive staging, cleanup,
source editing and workspace behavior.

## PDF outlines and file-open initialization

The MuPDF worker includes immutable PdfBookmark records with PdfInfo: hierarchy
level, title, zero-based internal page and optional point coordinates. External
or unsupported destinations have no internal page. PdfView supplies its outline
through the shared populate_outline hook, and NavigationPanel keeps bookmark
navigation separate from Typst source Locations. Panel input guards allow PDF
outline navigation independently of label/reference insertion readiness. The
active pane's PDF metadata version/error state triggers an outline refresh;
unchanged bookmark data retains the tree, selection and expansion state. Navigation
uses the active pane's existing page layout and supports continuous and single-row
modes. Current page tracking uses visible page area rather than the first sliver.

File opening constructs the final document before attaching a view. The view is
attached without a preliminary projection, activated without an early navigation
refresh, then projected and indexed once. The initial clean Typst buffer can be
reused; existing edits and draft owners are retained in their original sessions.
LyX imports use the same path with an unsaved baseline and source asset directory.
Already selected notebook notifications are ignored. Markdown's immediate style
pass leaves navigation to the opening host; deferred typing analysis still updates
its outline. Standard light toolbar styles are initialized before pane creation
and on theme changes, eliminating new-accent style broadcasts when opening files.
Regression tests require one final projection and one navigation refresh for new
Typst/Markdown files, no palette-style writes on open, and no Typst project
collection for PDFs.

## PDF links and classic themes

PdfInfo carries immutable per-page PdfLink records containing displayed-page hit
rectangles and internal destinations. The worker filters external actions while
scanning the same page metadata used by layout. Canvas hit testing reads only the
visible row and page metadata, applies layout scaling and scrolling, and navigates
the clicked pane through its existing go method. No file or network operations
run during hover or click handling.

The Plastik and QNX registrations share ui.themes.classic layout and original
image-generation code, with separate palettes and artwork states. Portable ttk
layout recipes are reused without sharing or mutating another theme's image
elements. Each application retains its theme images until root destruction.
Registration precedes saved-theme selection, making the new themes available
through the existing Preferences theme catalog.

## Archive-backed projects

services.typz owns validated ZIP extraction, manifest entrypoints, fingerprints
and atomic archive replacement. Original members, archive comments and manifest
bytes are retained; writers use the conforming Stored method and readers accept
Stored and Zstandard. Extraction validates relative paths, case collisions, file
types, counts and expanded sizes before materializing files.

ui.controllers.archives owns extraction jobs, project membership and writeback
of all open member documents. DocumentSession retains archive ownership while
keeping real extracted source paths for the existing editors and PDF service.
The archive contents dock browses cached member metadata and opens normal views;
UTF-8 assets without a specialized viewer use a literal text projection. Binary
assets without a registered viewer remain listed and preserved.

Archive roots are explicit in include indexing and preview requests. Preview
capabilities expose only a project-root string, without adding concrete session
dependencies. Recent-file history stores archive paths. Save As changes archive
identity without changing member paths. Close project uses normal document-close
checks before releasing extraction resources; application teardown abandons
pending extraction results without Tk callbacks. External archive changes block
writeback and retain local edits. External shell builds remain disabled for
archive members. Native builds compile the saved archive independently instead.

## Native document builds

`services.native_build` owns a lazily started, spawned compiler process, a small
result pipe and a private extraction workspace. Jobs contain captured paths,
settings and optional archive fingerprints; they never reference Tk or live
DocumentSession objects. The worker loads python-typst, extracts an independent
archive snapshot and atomically replaces a temporary PDF only on success. Polling
and cancellation do not wait on compilation in the GUI thread. Shutdown reaps
workers away from Tk. Process infrastructure is imported only when first used.

`BuildController` shares progress and Stop actions across shell and native
backends. It saves archive edits before capturing a job, maps session-owned PDFs
back to their source and configuration, and retains stable output paths so
subsequent builds refresh existing PDF sessions. Generated results use ordinary
file/view lifecycle support but are excluded from recent-file history and archive
membership. Temporary PDFs are removed at application teardown.

## Read-only image views

CanvasView centralizes the immutable source adapter, local zoom and viewer controls
for PDF and image tabs. ImagePane reuses the tiled pane geometry with pixel units
at 100 percent, while PDF panes retain 96/72 display pixels per point. This unit
choice is explicit in page_layout; per-view controls remain in the shared header.

ImageService specializes the existing serialized scan/render queue through worker
function hooks rather than copying its scheduler, cache or watch logic. Pillow
decodes one EXIF-oriented raster frame. python-typst compiles immutable virtual SVG
bytes into a transparent, naturally sized vector PDF once per file version; PyMuPDF
rasterizes only the visible regions of that generated PDF at the requested scale.
SVG decoding no longer uses MuPDF. Point-to-CSS-pixel conversion is explicit, and
the native font collection is reused through services.compilation.preview_fonts. Neither decoder is called from Tk. File snapshots close their source handles,
invalid updates retain the previous snapshot, and each split retains local display
choices while sharing the backend and bounded PNG cache. Native raster decoding
and source sizes are capped; zoom never allocates a full enlarged image.

Transparency is composited against a reusable worker-side checker tile. Fractional
raster tile sampling uses the full output dimensions so independent tiles align.
SVG pixel bounds are cropped after rasterization to avoid fractional clip overlap.
Image bytes bypass source indexing, references, saving and archive text decoding.
Archive image members use the ordinary file-type routing and shared lifecycle.

## Archive creation and membership changes

ArchiveProject.create builds the minimal main.typ/typst.toml project using exclusive
file creation. New-project work uses the archive worker and lazy dependency loader.
ArchiveChanges in services.typz_members plans additions, directories, moves and
recursive deletion against the portable-path and resource validation shared by
archive opening and saving. It preserves implicit parent directories explicitly
when their last file is moved, and stages filesystem changes before installing
metadata. Entrypoint moves update only the TOML entrypoint while retaining other
manifest data.

Membership changes set project.dirty independently of per-document dirty flags.
Save All and project/application close include this state when no member tabs remain.
ArchiveMembers coordinates imported files, session path changes, viewer backend
reloads and targeted cache invalidation. Moves preserve Document and view identities;
only relocated editors and changed manifest buffers are reprojected. Deletion closes
confirmed affected tabs through the shared workspace removal path.

ArchivePanel provides membership actions and keeps file/folder/root identities in
its tree model. ArchiveDrag owns mouse gestures, themed destination highlighting,
hover expansion and edge-scroll timers; mutations go through ArchiveMembers. No
platform DnD package is involved. The shared file chooser supports multiple selection
for imports without changing single-file Open/Save return values.

## External file drops

`ui.controllers.file_drop.FileDropController` enables tkinterdnd2 on the existing
Tk root after workspace construction. Registered DND_Files targets cover editor
panes and the archive panel, including floating panels. Floating re-registers the
new native toplevel; hover bindings omit the payload substitution so they do not
request selection data before a drop. Drops use Tcl list parsing,
retain file order, and defer ordinary open/import actions until the native drop
callback returns. Deferred actions capture their destination, check its lifetime
and are canceled during application shutdown. No OS drag sources are registered;
`ArchiveDrag` continues to own internal membership moves. Archive imports reuse
`ArchiveMembers.add_paths` and its existing atomic collision-checked changes.

`ui.file_icons` classifies paths through the shared file-type catalog without
filesystem queries. The archive panel retains a small fixed set of PhotoImages
and reuses them across membership refreshes.

## Project file associations

Linux installation declares the existing interoperable `application/x-typesetter`
MIME type for `.typz`, with ZIP as its superclass, and advertises the handler in
the desktop entry. `platform.file_associations` prepares narrowly edited user
MIME defaults, including existing current-desktop overrides and symlink targets.
Only the project type is assigned to TyX; other types, comments and fallback
applications are retained. These files use the installer's staged atomic writer
after the launcher, followed by MIME, desktop and KDE cache refreshes.
Windows installation adds `.typz` extension, content-type, Open With and capability
entries to the existing per-user handler. It does not write Windows UserChoice.

## Menu action artwork and shared command insertion

`ui.menu_icons` owns the action artwork catalog and bounded PNG/Tk image caches.
Popups retain their displayed images separately from the cache so eviction cannot
blank a visible row. Icons and toggle markers occupy separate columns. Menu
models export immutable PNG bytes through `export_item`; the global-menu adapter
passes these to DBusMenu without importing UI modules or transferring Tk objects.

The Insert submenu and toolbar popup share `MainWindowLayout` command population
and insertion. Submenu posting captures the text field that owned focus before
the menu opened, including staged component fields. Initial submenu labels are
available to desktop clients before the first post, and posting refreshes the
configured command list. File groups use separators without extra submenu layers.

## Editing quiet periods

`ui.editor.formatting.DocumentFormatting` owns per-view decoration timers. Source
projection stays synchronous; formatting reads the latest document after a real
350 ms quiet period, and explicit initial/view/font projections format immediately.
No timer captures a historical source/index or restores cursor/selection state.
Formatting changes have their own event for gutters and fragment autosizing.

`core.literal_editing` recognizes only stable raw/quoted contents and shifts the
existing syntax records. Quotes in markup content, delimiter edits and ambiguous
boundaries retain the parser fallback. It imports no UI or scheduler. Canonical
indexing and disk writes are never delayed by display timers. Argument fields
reset their own formatting timer; equation analysis uses the preview quiet period.


## Movable toolbar bands and basic Markdown

`ui.workspace.toolbars` owns two horizontal bands independently of document views.
The main toolbar contents and tab notebook keep their original widget identities
while their band docks in a top/bottom row or becomes a managed floating frame.
Only the tabs band expands on a shared row. Grip drags leave tab-reordering bindings
and the split workspace untouched. `settings.toolbars` validates persistent edges,
rows, order and floating geometry; these and the lock belong to WorkspaceSettings.
Floating geometry writes are debounced and flushed before application teardown.

`ui.markdown.basic` renders read-only Markdown for both bundled help and the reading
report. Help navigation, page history and external-link handling stay in the help
window. Menu popup fonts survive menu switches; a 512-entry per-popup width cache
is invalidated when the font changes and discarded with the popup. Initial menu
posting maps and grabs the popup once; switching a mapped popup does not force
unrelated idle callbacks to run.


## Work shared by document views

The document session owns one canonical Document and PDF/Image backend. Document
indexing remains lazy and shared. `core.analysis_cache` holds derived snapshot work
with a 64-entry, 2 MiB input budget. Edits/undo clear the root cache, and command-list
changes select a fresh cache. Fragment snapshots reuse their content layout and
Index through this root cache, while each fragment keeps independent text, undo,
selection and staged rename state. Nested fragments use the same analysis owner.
Indexes memoize immutable emphasis runs; incremental copies explicitly discard this
memo. Declaration context is cached by declaration boundary for render requests.

`PreviewController` interns matching immutable Requests in a bounded cache (256
entries, 2 MiB input budget), sharing their key computation. Renderer continues to
coalesce both pending and active work by content key, including actual size, zoom,
colors, preamble and project paths. Its result and Tk photo caches already serve
all equation, figure and inline-command bindings.

`ui.shared_images` owns decoded Tk resources for PDF/Image backends and Markdown
Documents. It contains no worker or source parser. One interpreter-wide LRU retains
at most 256 images/64 MiB estimated pixel data. A weak registry also finds images
still pinned by visible panes after LRU eviction. Worker services retain their
existing shared encoded tile caches. Reload generations invalidate decoded tiles
once per backend; Markdown keys include resolved path, file signature and target
zoom. Weak owner expiry is queued and pruned on the GUI thread, so cleanup never
calls Tk from a worker. Application teardown explicitly clears both registries.

Text tags, source-to-widget mappings, wrapping geometry and canvas items remain
per view because panes can have different widths, source modes and scroll positions.
Cache eviction or inputs exceeding budgets permit recomputation; live visible images
remain shareable through the weak registry.


## Configuration file inventory

`settings/configuration_files.py` maps each stored key to one of nine functional
files: appearance, colors, fonts, editing, inline commands, shortcuts, build,
workspace/history and spelling. `Preferences.path` remains the legacy primary
file; its sibling category files override only their owned keys when loading.
Migration is read-only until the next save, which removes moved keys from the
primary file after writing all category files. Changed payloads and rollback
copies are staged before any replacement; unchanged files are not rewritten.
Portable settings ZIPs contain selected category JSON files. Exports stage the
archive beside its destination and atomically replace it. Import reads bounded
known members in memory without filesystem extraction. Duplicate categories,
unsafe paths and invalid selected values are rejected. The category chooser
runs before the export destination picker and after ZIP inspection on import.
Selective staging touches only selected form groups, preserving pending edits
in other categories. The separate palette exchange retains its versioned JSON
format and single-file `SettingsStore` writer.

`ui/dialogs/configuration_files.py` lists the shared file inventory and displays
bounded, read-only saved file contents. It refreshes on tab activation or Apply,
without polling during editing. The same inventory drives uninstall review,
optional preference removal and protection against exporting over active files.


## Resetting configuration

`Preferences.defaults()` uses the same settings decoder as loading, with an
empty migrated input and no filesystem access. A confirmed reset stages this
complete snapshot and immediately applies it through the ordinary validated,
transactional category writer and live preference activation. Declining leaves
saved and draft settings untouched. Inline component edits must be completed
before clearing configured commands; document source is retained.

Build configuration validation supports an empty mapping and empty active name.
Flat build/render settings remain usable without creating a named profile.
Legacy saved build fields still migrate into Default. The Build preferences list,
selector and menu tolerate an empty list, and creating, duplicating or deleting
the last profile preserves this invariant through unrelated saves and restarts.


## Windows Start-menu publication

`platform/application_identity.py` shares the stable application ID across native
windows, shortcut metadata and the document ProgID. The Windows GUI bootstrap
sets it before creating Tk windows. `platform/windows_shortcut.py` supplies the
PowerShell interop for the native IPropertyStore API: WScript.Shell writes the
link, then its System.AppUserModel.ID is committed and read back through Shell.
Native interop requires no extra Python package.

Shortcut generation and validation happen before publishing files. After the
atomic file writer finishes, the installer reopens the final shortcut and checks
its target, arguments and application identity before returning success. It sends
explicit create/update and Programs-directory notifications, separately from
association refreshes. Uninstall similarly notifies shortcut removal. The review
and completion UI retain the resolved redirected Programs location and expose it
through a user-invoked folder-opening action. A native Windows-only test
exercises actual .lnk creation and validation; other hosts run isolated mocks.
