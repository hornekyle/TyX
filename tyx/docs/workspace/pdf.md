# PDF viewing

Open a `.pdf` file with File → Open, Open Recent or the command line. It opens in
a normal document tab alongside Typst files. Tabs can be reordered, switched,
closed and split using the existing workspace controls. PDF files are read-only:
viewing, zooming and refreshing never write the file. Editing and saving controls
are disabled, and Save All skips PDF content.

PDF rendering uses MuPDF through **PyMuPDF**. Install it into the same Python
environment that runs TyX:

```sh
python -m pip install PyMuPDF
```

The installer checks imports without testing package versions. Ordinary Typst
editing still starts without PyMuPDF; opening a PDF then explains the missing
dependency. The source distribution declares PyMuPDF as a dependency.

## Local controls

Each pane has its own page number, zoom and display choices in a single toolbar
row shared with the split, swap and close controls above the page canvas. Splitting a PDF
shares the document and render service while keeping the display controls
independent. Selecting another file does not change the pane's choices. In narrow
split panes, small arrow buttons scroll the type-specific controls sideways. The
shared split, swap and close buttons remain visible on the right.

- **Continuous:** scroll vertically through successive rows. Turning it off
  shows only the current page or row; the scrollbar can still pan within a tall
  page. It does not reveal the next row.
- **Side by side:** pack as many pages into each horizontal row as the available
  width and chosen zoom permit. Turning it off limits rows to one page. Resizing
  the pane or changing zoom recomputes row membership.
- **Fit page:** choose a common scale at which every page size can fit entirely.
- **Fit height:** fit the tallest page to the pane height.
- **Fit width:** fit the widest page to the pane width. This normally leaves one
  page per row, even with Side by side enabled.
- **Custom zoom:** type a percentage and press Enter. Numeric zoom snaps to 10%
  increments, from 10% to 1600%. The menu offers 70%, 80%, 90%, 100%, 110%,
  120% and 130%, alongside the fit modes. At 100%, 72 PDF points map to 96 pixels.

These continuous and non-continuous semantics follow Okular's distinction
between page arrangement and scrolling. Adaptive row packing is TyX's version
of an overview arrangement; it does not impose a fixed two-page spread.

Use the page field and Enter to jump to a page. Previous/Next arrow buttons,
Left/Right and Page Up/Page Down move between rows. Home/End jump to the first
or last page. In non-continuous mode, the wheel changes pages or side-by-side rows. In
continuous mode, the wheel scrolls vertically. Up/Down and the scrollbar pan
within a page; Ctrl+wheel changes the pane's zoom.
Horizontal scrolling remains available when a page exceeds the pane width.
Ctrl+wheel advances numeric zoom in 10% steps, accumulating high-resolution wheel
events just like the main editor. While scrolling, only blank page boxes are
shown. Their geometry updates immediately; tile requests resume after 300 ms
without another zoom step. Existing in-flight work may finish in the background,
but intermediate images are not displayed. Other panes and file monitoring
continue normally. There is no persistent read-only status label; loading and
reload errors appear only when needed.

## External updates and rendering

The render process checks the file signature about once a second, including
while another tab is active. An updated PDF replaces the loaded snapshot and
invalidates its tile cache. Each pane keeps its display choices and clamps its
current page if the new document is shorter. Reload requests an immediate check.

MuPDF works in one separate process per open PDF, with serialized calls; no
MuPDF document is shared with Tk or with rendering threads. The process reads a
stable byte snapshot and closes the source file, allowing rebuild tools to
replace it on Windows as well as Linux. A missing, invalid or changing file
shows a local diagnostic while the last valid display remains available.

Only visible 512-pixel tiles are rendered. Each document's PNG cache is bounded
to 128 tiles and 32 MiB; Tk images are retained only for visible tiles in each
pane. Hidden panes stop requesting tiles. Large zoom values do not rasterize a
whole enormous page at once. PDF page colors are displayed as authored.

This initial viewer does not provide text selection/search, interactive forms,
annotations or password entry. Encrypted PDFs requiring a password show a local
error. It does not modify PDF files or add PDF export to Typst editing.

The Reload button is grouped on the left with the other view options. The active
pane toolbar uses the light version of its document identity color, as in text views.

## Bookmarks in the document outline

The Document outline panel (F8 by default) displays the PDF's bookmark hierarchy.
Double-click an entry, press Enter, or use Go to selection to jump to its page
and destination position. Navigation uses the active split pane and preserves
its zoom and display options. Collapse all and manual branch expansion work as
for text outlines. Bookmark selection and collapsed branches are retained across
reloads when their entries still match. PDFs without bookmarks show an empty
outline message; bookmarks update automatically when the file changes.

Bookmarks pointing outside the current PDF remain listed, but are not opened;
TyX shows a status message explaining that the target is not an internal page.
The label/reference panel remains disabled for read-only PDFs. Bookmark metadata
is read in the MuPDF worker; PDF contents never enter Typst project indexing.

## Links inside pages

Click a link to another location in the same PDF to navigate the clicked pane.
The pointer becomes a hand over supported internal links. Navigation preserves
zoom and display choices, including side-by-side and non-continuous arrangements.
Link rectangles and destination points follow rotated pages and scrolling.
Web links, links to other files and launch actions are ignored. Link metadata
refreshes automatically when the PDF changes.
