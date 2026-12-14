# Documents and source

Use **File → Open** to open documents in tabs. **Ctrl+N** creates a document, **Ctrl+S** saves, and **Ctrl+W** closes the active tab. Change default shortcuts in [Preferences](../settings.md#keyboard-shortcuts).

Saving also keeps edits in any open equation, figure or custom-command inset,
including nested insets and edits staged in another view of the same file.
There is no inset confirmation dialog during Save, Save As or Save All, and
saving does not wait for equation preview rendering. Closing or discarding
work still uses the existing confirmation process.

Drag an open file's tab along the tab strip to change its position. Tab order is
also used by next/previous-tab shortcuts. Moving a tab preserves its document,
undo history, split views and any staged component edits. The close button and
middle-click continue to close the tab under the pointer.

## Cursor movement and symbol completion

Ctrl+Left/Right moves to the previous/next word start; Ctrl+Shift+Left/Right
extends the selection. Punctuation and whitespace separate words, while
underscores and Unicode combining accents remain part of identifiers. Folded
equations and blocks remain atomic when navigating in the writing view.

LaTeX-to-Unicode completion is available throughout editable document text,
source view, captions, bodies, command argument fields and equation drafts.
Type a backslash and a prefix such as `\alp`; arrows navigate suggestions,
Tab or Enter inserts the selected Unicode symbol, and Escape dismisses the
menu. Each substitution is one undo step. Existing reference completion works
alongside symbol completion. Completion keys remain configurable in Preferences.

Emoji completion uses the same controls with `:` instead of `\`. Names come
from Typst's `emoji` module: for example, `:face.grin` inserts 😀,
`:face.smile` inserts 😄, and `:heart` inserts ❤️. Dotted variants are supported,
and no closing colon is needed. The bundled catalog works offline in the same
editable surfaces as LaTeX completion.

## Source and indentation

The per-pane **Source view** toggle exposes the complete source. Labels are bold purple, commands bold red in the configured monospace font, and list markers and definition terms bold green. Tab indents selected complete lines; Shift+Tab removes one configured indentation unit, including mixed leading tabs and spaces. Without a selection Tab inserts a tab, and Shift+Tab unindents the current line. Indentation is a single undoable edit and works in inline text fields as well.

## Raw text

Backtick-delimited raw text displays in a monospaced font and blue by default, including its literal delimiters. Its font and color take precedence over surrounding formatting; for example, raw text in a bold green definition term stays in the raw style. A single-backtick raw span remains inline even across a newline. Three or more matching backticks use the block style when they contain a newline; on a single line they use the inline style. Empty raw text uses two backticks.

Change the two raw colors in [Colors](../settings.md#colors) and the raw font in [Fonts](../settings.md#fonts). Editor styling preserves the source text.

## Tab width and indentation

Set Tab width (em) under [Preferences → Appearance](../settings.md#appearance). The default is 2 em; values from 1 to 16 are supported, including fractions. One em equals the displayed font size, rather than the width of a space or the letter M. Tabs advance to the next multiple of this interval. Equal-sized fonts have equal tab intervals even when their space widths differ. Font-size and zoom changes recalculate the tab stops. Existing space-count preferences are converted once using two spaces per em as an approximation; review the new value if needed.

Tab indents selected lines by one tab. Shift+Tab removes one indentation unit from their leading whitespace, handling tabs, spaces or mixtures using their actual displayed widths. Space-only indentation removes the minimum whole characters needed to cover one unit; it never splits a character. The first space after a list identifier (`-`, `+`, an explicit number, or `/ Term:`) advances visually to the next tab stop. Itemized and enumerated text wraps to that stop. Definitions wrap one tab width beyond the leading indentation of their source line, independently of the term length. Only the first separator space receives this advance; additional spaces remain ordinary spaces. Existing separator tabs use the same display behavior. Changing this preference updates existing editor fields and folded previews without converting characters or changing the saved document.

## Label completion

Type `@` in prose to list existing labels, then continue typing to filter by prefix. The popup shows the target and file. It includes the current document and followed includes, works inside figure captions/bodies and custom command fields, and does not read files on each keystroke. Code references such as `#ref(<eq-` also complete existing labels. New markup labels, comments, math, raw text and quoted strings do not trigger completion. Arrow keys select, Tab or Enter accepts, and Escape closes the popup. Completion shortcuts are configurable with the symbol completion shortcuts in Preferences.

## Undo and redo

Undo and redo share history across views of a document. Nearby typing is grouped; compound actions such as indentation or label renaming are single transactions. History stores changed text and is bounded to keep long sessions responsive. See [editing performance](../performance.md) for limits.

See [writing topics](index.md) or [Contents](../instructions.md).

## Bold and italic text

`*strong*` displays bold and `_emphasis_` italic at word boundaries; `*_both_*`
combines them. `#strong[content]` and `#emph[content]` also style their content.
Source markers stay visible and save unchanged. Nested emphasis toggles italics.
Raw text retains its own font. Styling works in caption/body editors and follows
font preferences and zoom while retaining heading fonts and definition colors.


## Code expression boundaries

Code styling follows complete `#if`/`else`, `#while`, `#for`, `#context` and chained
call expressions. Code groups, embedded declarations, strings, comments and
content blocks keep distinct boundaries, so a bracket inside a code string does
not close surrounding markup. Incomplete groups remain code while being edited;
restoring a closing delimiter restores the following prose styling.


## Paste and surround selections

Keyboard or menu paste replaces the highlighted range. This applies in document
and source views, staged equations, captions, bodies, argument fields and entries.

Under Preferences → Editing, enter one opening/closing character pair per line.
Defaults are parentheses, square brackets, braces and matching single/double
quotes. Typing an enabled opening character surrounds the selection, preserving
the selected source (including folded equations). The original content remains
selected, so additional pairs can nest. In text editors, wrapping is one undo
step. Without a selection, characters are typed normally. Clear the pair list to
disable wrapping; pairs such as `**` or `__` can enable Typst emphasis wrapping.

Splitting a view divides only that pane. Existing divider positions are retained,
including nested splits; closing or swapping panes also retains the remaining
split proportions. Drag dividers to choose the pane sizes.

The active pane toolbar uses the light version of the document identity color
shown on its border. Inactive pane toolbars use the normal application theme.
The highlight follows the active pane when switching between splits or files.

Opening an equation editor immediately displays its existing rendered image when
the source, context, font, zoom and colors match. While editing, the previous
preview stays visible until a replacement is ready. Unchanged equations do not
require another render merely because their editor was opened.
