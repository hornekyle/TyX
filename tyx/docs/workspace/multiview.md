# Multiple views

Use **View → Split Horizontally** for top/bottom panes or **Split Vertically** for side-by-side panes. You can split any focused pane again to make a nested layout. Drag a divider to resize its pair. New panes initially show the same document.

There is one document tab strip above the entire workspace. Click a pane, then choose a document tab to display that file there. A file can appear in several panes. With only one document open, the global tab strip stays hidden as before.

## Identity and controls

Each document tab has a small colored symbol. Every pane of that document shows the same symbol at the upper right and uses its color for the border. A tooltip on the symbol identifies the file. Two adjacent split buttons create top/bottom or side-by-side panes directly from that view. Their tooltips identify the direction. The remaining buttons swap the pane with its pair, or close the pane. If the pair is itself split, Swap exchanges the pane and that split subtree. A document stays open when one of its views closes. The last pane cannot be closed through its view controls. Closing a document tab closes all its views after the normal unsaved/draft checks.

## Editing

Views of a file share its source and undo/redo history. Their cursor positions, scroll positions and Source view settings are independent. Zoom is shared by views of the same file. Edits, replacements, component commits and external reloads update every view; unchanged equation images are retained.

Inline equation, figure and command edits remain staged until applied. Apply or cancel a staged edit before editing the same file from another pane. Switching to a different document retains staged edits; closing a pane containing a draft asks how to handle it. Editing another file is unaffected.

Assign split shortcuts in [Preferences](../settings.md#keyboard-shortcuts). See [navigation](navigation.md), [external file changes](external-files.md) or [workspace topics](index.md).
