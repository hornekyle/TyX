# Files, includes and navigation panels

References lists only labeled figures, equations and headings, with references beneath each label. Document outline lists headings independently. Literal local `#include "file.typ"` directives are followed recursively; included files can open in their own tabs. Computed includes and package include paths are not indexed.

Use **Collapse all** at the bottom of either navigation panel to close every tree branch. The collapsed state survives a panel refresh. **F9** toggles references, **F8** toggles the outline, and **F4** toggles build output. Remap these actions, or bind **Toggle find and replace panel**, in Preferences → Keyboard shortcuts.

## Document statistics

**View → Document statistics** reports prose words, equations (including unlabeled
and nested equations), label definitions, reference occurrences, figures, tables,
and each present configured inline command by name. Figure-wrapped tables count
as tables rather than figures, including when the `#table` call follows setup
commands or appears inside a layout wrapper in the body. The report uses the current file's literal source;
it does not expand includes or generated content. Apply pending component edits
before reporting them.

The status bar shows the number of prose words in highlighted text, including
caption and body editors. Code, math and raw text are excluded. Numbers count as
words; apostrophes and hyphens within a word keep it together. Counts describe
source prose rather than the final typeset output.

## Reading level

**View → Reading level** estimates the English reading difficulty of the active document. The report shows four metrics with their formulas and input counts:

- **Flesch Reading Ease:** `206.835 - 1.015(W/S) - 84.6(Y/W)`. Higher scores mean easier prose; the usual scale is 0–100, but actual scores can lie outside it.
- **Flesch–Kincaid Grade Level:** `0.39(W/S) + 11.8(Y/W) - 15.59`. Estimates a U.S. school grade from sentence length and syllables per word.
- **Automated Readability Index:** `4.71(C/W) + 0.5(W/S) - 21.43`. Estimates a U.S. grade from letters/digits per word and words per sentence.
- **Coleman–Liau Index:** `0.0588(100L/W) - 0.296(100S/W) - 15.8`. Estimates a U.S. grade from letters and sentences per 100 words.

`W` is words, `S` is sentences, `Y` is estimated syllables, `L` is letters and `C` is letters plus digits. Punctuation, spaces and hyphens are not counted as letters/characters. Grade scores are shown without clipping, including values below 1 or above 12.

Only indexed literal prose in the current file is assessed, including headings, captions and body text. Code, comments, math, raw text, labels and references are excluded; includes and generated output are not expanded. Pending component drafts are excluded until applied. Formatting does not change the document or its saved state.

Paragraphs and structural blocks separate unterminated fragments. Sentence splitting handles common abbreviations, initials and decimal points, but remains heuristic. Syllables use vowel groups, spelling rules and common exceptions, rather than a pronunciation dictionary. Hyphenated parts are counted separately; numeric tokens count as one syllable. These assumptions affect Flesch scores, especially for names, acronyms and technical terminology. Short samples receive a caution. These English formulas measure word and sentence length, not subject knowledge or actual comprehension.

The action is configurable under **Preferences → Keyboard shortcuts → Reading level** and is initially unassigned.

Formula references: [Microsoft’s Flesch definitions](https://support.microsoft.com/en-us/word/get-your-document-s-readability-and-level-statistics-in-microsoft-word), and [published readability formula summaries, Appendix E](https://aclanthology.org/2020.paclic-1.4.pdf).

## Recent files

Use **File → Open Recent** to reopen a recently opened or saved file, or activate its existing tab. Files appear newest first with their folders, without duplicate entries. **Clear Recent Files** erases the history. Choose the number to remember in [Preferences → Appearance](../settings.md#appearance); zero clears it, disables the menu and stops remembering files. Missing files produce the normal open error and remain listed so temporarily unavailable locations can be retried.

## Docking panels

Drag a panel header to any outer edge, onto a workspace view to make a split,
or outside the window to float it. Each non-floating panel has a compact tab on its edge bar: click to show or hide the panel. The
small minus button in its header also collapses it. Left/right tab labels are
vertical; top/bottom labels are horizontal. Tabs show which panels are open and
support Tab navigation with Enter or Space to toggle.

Drag an edge-bar tab or an open panel header along its dock edge to change the
panel order. The status bar indicates the insertion point; drop before or after
another panel. Open panels and collapsed tabs share the same saved order.
Dragging a collapsed tab does not open its panel. You can also move a tab to
another existing dock edge without changing its visibility.

The header menu or a right-click on an edge tab changes its docking position.
See [Multiple views](multiview.md#panel-views) for workspace docking and resizing.
**View → Panels** also restores hidden panels at their last edge. Hidden panels
retain their contents, size and edge across restarts. Floating panels have no
edge tab until hidden or docked again. References remain unavailable until their
document projection is ready.

## Document tabs

The document tab strip appears when more than one document is open. With a single open document it is hidden, leaving more room for editing. The current filename remains in the window title. Opening another document restores the tabs automatically.

See [workspace topics](index.md) or [Contents](../instructions.md).

When a component is being edited in another split view, search replacements ask
to finish that edit before changing the document. Applying it may invalidate
search results; use Find all again before replacing. Changing the configured
inline-command list requires applying or cancelling edits in every view first.
