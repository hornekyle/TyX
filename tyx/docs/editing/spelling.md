# Spell checking

Toggle **Spell check** in the main toolbar. Choose a detected dictionary under **Preferences → Spelling**. The setting persists between launches. TyX uses the device’s Enchant library and its installed dictionaries; if the list is empty, install Enchant and the desired dictionaries, then restart the application. No dictionary downloads or network requests are performed.

## Checking and corrections

Spell checking starts after you stop typing for 700 ms. Every new edit cancels the pending timer and starts it again. After the first pass, ordinary typing checks only newly inserted or changed words. Existing words on the same line keep their results and underlines. Splitting or joining words checks the resulting fragments; whitespace changes that leave words intact need no dictionary checks. Syntax and URL/email changes recheck text whose spelling eligibility changed. Undo, bulk edits and dictionary changes can require a full pass. Checks run in the background, and stale requests are cancelled. Existing underlines follow unchanged words without being recreated when you type or the editor repaints. Misspelled words receive red squiggle underlines. Right-click a word for up to five suggested corrections directly in the editor context menu (without a submenu), ignore it for this session, or add it to the selected personal dictionary. Corrections participate in normal undo. Prose inside editable figure captions and command bodies is checked too. Folded read-only previews are not spell checked; unfold them to edit and check their prose.

## Excluded source

Typst directives, code expressions and argument lists, strings, raw/code blocks, comments, math, labels and reference names are excluded. Natural text in markup content such as `#strong[prose]` is checked. URLs and email addresses are skipped.

See [writing topics](index.md), [keyboard shortcuts](../settings.md#keyboard-shortcuts), or [Contents](../instructions.md).
