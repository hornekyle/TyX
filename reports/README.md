# TyX 0.57.2

Windows installation now assigns a TyX-specific identity to the Start-menu
shortcut and running application, verifies the published shortcut before
reporting success, and refreshes the Programs folder. The completion dialog
shows the exact shortcut path and an Open Start-menu folder button. Find the
application in Start → All apps; installation does not pin it automatically.

Folded figures now display their label beside `#figure` on the same header line,
using the configured label color. Document source remains unchanged.

Configuration Files now offers Export settings, Import settings and Reset all
settings on one row. Reset asks for confirmation, then immediately restores every
configuration category to its initial defaults. Named builds, inline commands
and recent history are cleared; documents stay open. The empty build list stays
empty after saving or restarting, and new configurations can be added normally.

Settings export now offers a category checklist before choosing a ZIP destination.
All categories start selected, with Select all for quick selection. Import opens
a ZIP, then offers its available categories for selective import. Cancelling
leaves settings unchanged; confirmed imports remain pending until Apply or OK.

Settings now save to nine category files, including separate editor colors and
inline commands. Existing combined preferences migrate on the next save.
Preferences → Configuration Files lists every location and offers a read-only
viewer of the selected file. Complete settings import/export remains available
as a single portable backup. Color controls share a consistent two-column grid.

Help → Install now scans the selected Python environment and shows package status,
interpreter details and Create/Replace file changes before Install or Cancel.
Version and missing-package warnings do not block installation. Help → Uninstall
reviews removal of TyX files and registrations while keeping Python packages and
documents; saved preferences can optionally be removed.

Preferences → Colors exports/imports color schemes. Configuration Files exports/imports
complete saved settings, including build configurations and workspace layout.
Imports remain pending until Apply or OK; Cancel preserves existing settings.

Split views share syntax and fragment analysis, equation/block requests and results,
and decoded PDF, image and Markdown previews. Bounded caches preserve visible images
across eviction and invalidate results after source edits or file reloads. Scroll,
selection, source mode and PDF/image view controls stay local to each pane.


The main toolbar and open-file tabs now have draggable grips, top/bottom docking,
floating windows, remembered locations, and **View → Lock toolbar location**.
The tab strip fills the remaining space on a shared row. Menu switching reuses fonts
and bounded text measurements without flushing pending editor idle work. The reading
level report uses the shared basic Markdown renderer, and the Panels preferences
no longer overlap the Archive contents dropdown.


Typing updates text and undo immediately; document syntax decorations now wait
for a 350 ms pause. Argument and equation editors also defer expensive styling.
Stable string/raw edits avoid reparsing, long-string scanning and gutter updates
are faster, and unused spacing images are released.

File actions are grouped into New, Open, Import, Save, and Close/Exit sections.
Open Recent immediately follows Open; Import LyX has its own section. Insert →
Inline commands shares the toolbar command picker and inserts empty arguments
and bodies at the original cursor. Menus now have distinct action icons, with
check/radio indicators retained and matching artwork exported to desktop menus.

Archive contents lists folders before files at every level, sorting each group
alphabetically without regard to case.

Help → Install now registers `.typz` project archives and configures them to open
in TyX, including Linux MIME/default associations and Windows file registration.

Archive contents now shows folder and file-type icons. Drop files from a file
manager onto an editor pane to open them, or onto Archive contents to copy them
into the pointed folder. External drops use tkinterdnd2; existing archive moves
remain available. Additions are committed when the project is saved.

Rebuilding an archive refreshes an already displayed PDF in place, preserving the
active editor pane instead of switching its document to the output PDF.

Native build errors now retain Typst source locations, excerpts and include traces,
with archive member paths shown relative to the project root.

Build output is available under View → Panels and F4; its duplicate Build menu
entry has been removed.

Build settings now live in named configurations. Manage them in Preferences → Build,
and select one beside the toolbar Build button or under Build → Configuration.
The python-typst method builds Typst sources and `.typz` archive entrypoints, opens
the result in a PDF tab, and refreshes that tab on subsequent builds.
See [building documents](../tyx/docs/workspace/build.md).

SVG image viewing now uses python-typst to compile a transparent vector snapshot.
The viewer reuses it for tiled zoom and scrolling, and SVG dimensions follow CSS
pixels at 96 dpi. No extra dependency is required.

Create new `.typz` projects and manage their files in Archive contents. Add files,
create files/folders, delete subtrees and drag items between folders. Open tabs
retain their edits and identities when moved, and entrypoint moves update the
manifest. Structural changes remain pending until the project is saved.

Raster images and SVG files now open in read-only document tabs, including from
archive projects. Local fit/zoom controls, debounced Ctrl+wheel zoom, tiled rendering
and external-file updates follow the PDF viewer. SVG is interpreted by python-typst, with the resulting PDF tiled by PyMuPDF;
raster formats use Pillow. See [image viewing](../tyx/docs/workspace/images.md).

Open `.typz` project archives and browse their contents in a dockable panel.
Member files open in ordinary tabs; Save commits edited members together while
preserving other assets and manifest settings. See [archive projects](../tyx/docs/workspace/archives.md).

PDF links to locations inside the same file now navigate the clicked pane; external
links are ignored. Plastik and QNX are bundled ttk themes selectable in Preferences.

The document outline now shows PDF bookmarks and navigates the active PDF pane.
Opening files avoids intermediate blank projections, duplicate navigation rebuilds
and toolbar-style broadcasts across existing editor panes.

Component editors are separated into focused equation, block and argument modules.
Document registries and editor/preview presentation use small structural interfaces
while the original component class imports remain available.

Architecture cleanup keeps settings independent of application code, centralizes
equation image ownership, and adds a repeatable package-boundary check.

Opening a rendered equation immediately reuses its existing image. Equation
editing shares syntax analysis, cancels redundant preview timers, and avoids
render queue entries and change events for already displayed results.

Equation and figure editors open without redundant global restyling or full-window
geometry scans. Equation resizing no longer broadcasts theme changes.

The active view toolbar uses the light version of its document identity color.
PDF Reload is grouped with the other left-aligned view controls.

Splitting a view preserves existing pane sizes, including nested dividers.

Markdown tabs now display local image previews and bordered errors for missing images.
Source view is available in the per-pane controls for Typst and Markdown.
New documents are always Typst; existing Markdown files can still be opened.

A Python/Tkinter writing editor for ordinary `.typ` documents, with equation previews,
recursive figure/command editors, labels and references, multiple documents and
split views, and support for editing existing Markdown files. There is no
application-specific document format.

## Run

Use Python 3.10 or later with Tkinter and the supported dependencies:

```sh
python -m pip install typst Pillow PyMuPDF tkinterdnd2 tomlkit "backports.zstd; python_version < '3.14'"
python TyX-0.57.2.pyz main.typ other.typ
```

On Linux, install the distribution's Tkinter package if it is missing; on Windows,
enable Tcl/Tk in the Python installer. The executable ZIP runs the `tyx` module. Extracted source also runs with
`python -m tyx`, or can be installed with `pip install .`.

Launch with `python TyX-0.57.2.pyz --render-threads 6 main.typ` to select six rendering threads (default four). Set a persistent count in Preferences → Build → Render threads. Font data is reused, while each preview gets a fresh compilation world so changed imports and assets remain visible. Restart TyX after installing system fonts.

Equation previews use the Python Typst library directly in a bounded pool of four threads inside a background process. The process keeps the interface responsive even when a native binding holds Python’s GIL.
They do not require a Typst CLI. Configured build commands use their own tools.
Help → Install supports Linux and Windows from the same archive. It defaults to
the Python running the editor and permits selecting another environment. Linux
gets an Office launcher; Windows gets a per-user Start-menu shortcut, icon and
`.typ` Open with registration. A dependency and proposed-work report precedes
installation; package warnings are advisory.
See the installation guide below.

## This release

Markdown files now open as editable tabs with heading navigation, bold/italic,
inline and fenced code, lists, quotes, links and comment styling. The pane toolbar provides Source view; Save As suggests `.md`. Markdown shares undo/redo, Unicode word
navigation, clipboard/selection behavior, zoom, spelling, find/replace, split
views and external-change review with the Typst editor.

See [Markdown editing](../tyx/docs/editing/markdown.md). Source syntax is preserved;
Markdown is never converted to Typst. No additional dependency is required.

## Help

Help → Instructions opens the bundled Markdown guide with linked pages and a
heading outline. Topics cover writing, equations/completion, figures/commands,
spelling, navigation/includes, split views, find/replace, live builds, external-file
review/merge, installation and preferences.

- [Guide](../tyx/docs/instructions.md)
- [Preferences](../tyx/docs/settings.md)
- [Installation](../tyx/docs/workspace/installation.md)
- [Editing performance](../tyx/docs/performance.md)

TyX, BeOS, Irixium, Plastik and QNX themes are bundled. KDE Plasma follows desktop colors/fonts;
other detected Tk themes remain available. Optional Linux global-menu support
uses `dbus-next>=0.2.3,<0.3`; local menus work without it. Window Buttons diagnostics
and their optional repair are described in the guide.

## Development

```sh
python -m pip install -e '.[test]'
python -m pytest
python build_zipapp.py ../TyX-0.57.2.pyz
```

GUI tests need a display. On a headless Linux machine use an available virtual X
server. The archive includes source, tests, icons and documentation, but excludes
bytecode, private files and generated build directories. It does not bundle Python
or third-party packages.

See [ARCHITECTURE.md](ARCHITECTURE.md) for package boundaries, controller ownership and extension guidance.
