# Markdown editing

Open `.md`, `.markdown`, `.mdown` or `.mkd` files with File → Open, Open Recent,
or the command line. Extension matching is case-insensitive. New creates a Typst document.
Existing Markdown files can be edited and saved; Save As defaults to `.md`.

Markdown is edited as its original source. Markers remain visible and editable;
formatting changes are Tk text decorations, not a conversion or serialization.
Unmodified saves retain the original bytes, including a UTF-8 BOM and CRLF line
endings. Edited saves retain the document's line-ending and BOM preferences.
Saving under another extension does not convert Markdown into another language.

## Shared writing tools

The Markdown view uses the same document history, editor events and workspace as
Typst: undo/redo, selection replacement, configurable selection bracketing,
indentation, Unicode word movement, LaTeX-to-Unicode completion, line numbers,
zoom, spelling, find/replace, split panes, tab ordering and recent files remain
available. External changes use the normal text-file review, reload and merge
workflow, including undoable reloads. Spelling checks prose while omitting code,
HTML comments and link destinations.

Headings use the configured heading font and populate the document outline.
Bold and italic text use the same font composition as Typst, with Markdown's
`**bold**` / `__bold__`, `*italic*` / `_italic_`, and combined emphasis. Inline code
and fenced/indented code use the raw-text font and colors. Lists share the green
marker style and hanging wrap margins; quotes, links and comments use existing
palette roles. Both ATX (`#`) and basic Setext (underlined) headings are indexed.
Task-list markers and strikethrough receive source decoration as well.

Source edits update the text and positions immediately. Parsing, decoration and
outline rebuilding coalesce after 120 ms without typing, avoiding a full Markdown
scan for each character. Bulk changes and initial loads can style immediately.

## Images and controls

The per-pane toolbar includes Source view alongside the shared pane and splitting
controls. Source view hides text decoration and image previews, leaving editable
plain Markdown. Each split pane has its own toggle.

Local images referenced by `![description](path)` or reference-style image links
are displayed alongside their editable source. Relative paths are resolved from
the Markdown file's directory; percent-encoded paths and angle-bracket paths with
spaces are supported. Images use Pillow's supported formats and are bounded to a
preview size. Missing or unreadable files show a bordered error box. Remote URLs
are not downloaded. Image syntax inside code or comments stays literal.
Image previews never become part of saved source, and unchanged decoded images
are reused during editing. There is no background image-file watcher.

Insert → Heading and Insert → Table insert Markdown syntax in a Markdown view.
Typst-specific equation, figure, custom-command and reference insertion controls
are disabled. Typst-looking text, dollar-delimited mathematics, `@references` and
hash commands remain literal Markdown source and never create Typst components.
Source view never changes the saved document.

The highlighter is conservative source decoration, not a complete CommonMark or
GitHub Markdown renderer. HTML is not executed, mathematical extensions are not rendered, and tables
remain editable pipe-delimited source. Saved content
is independent of the highlighter and remains compatible with the Markdown
processor used by the document. No new Python package is required.
