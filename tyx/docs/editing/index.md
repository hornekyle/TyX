# Writing and editing

Choose a writing topic:

- [Documents, source and indentation](documents.md)
- [Equations and symbol completion](equations.md)
- [Figures and custom commands](figures.md)
- [Spell checking](spelling.md)

See also [workspace tools](../workspace/index.md) and [preferences](../settings.md).

## Editor context menu

Right-click in an editor for Cut, Copy, Paste, Delete selection, Undo/Redo,
Select all, and selection indentation. Existing selections are preserved when the
menu opens. The same clipboard actions work in inline equation and argument code
fields, captions, and bodies. Unavailable actions are disabled.

Misspelled words add up to five corrections, Ignore word for this session, and
Add to personal dictionary directly to the menu, separated from editing actions.
Clicking outside the menu or pressing Escape dismisses it.

Right-click a label or reference for **Copy as Reference**: `<intro>` or `@intro`
copies `@intro`. Labels requiring explicit reference syntax copy `#ref(<label>)`.
The document and selection stay unchanged; unresolved references can also be copied.

Right-click a reference for **Jump to definition**, including definitions in
included files. Unresolved or not-yet-ready references have the action disabled.
Folded equations, figures, and custom commands offer **Edit** and **Copy source**
actions; read-only previews can open their containing block. **Find and replace**
is also available in document text editors.

The Menu key or Shift+F10 opens the context menu at the caret. Remap or disable
**Editor context menu** under [Keyboard shortcuts](../settings.md#keyboard-shortcuts).

- [Markdown editing](markdown.md)
