# Multiple views

Use **View → Split Horizontally** for top/bottom panes or **Split Vertically** for side-by-side panes. You can split any focused pane again to make a nested layout. Drag a divider to resize its pair. New panes initially show the same document.

There is one document tab strip above the entire workspace. Click a pane, then choose a document tab to display that file there. A file can appear in several panes. With only one document open, the global tab strip stays hidden as before.

## Identity and controls

Each document tab has a small colored symbol. Every pane of that document shows the same symbol at the upper right and uses its color for the border. A tooltip on the symbol identifies the file. Two adjacent split buttons create top/bottom or side-by-side panes directly from that view. Their tooltips identify the direction. The remaining buttons swap the pane with its pair, or close the pane. If the pair is itself split, Swap exchanges the pane and that split subtree. A document stays open when one of its views closes. The last document pane cannot be closed through its view controls, even if other panes contain panels. Closing a document tab closes all its views after the normal unsaved/draft checks.

## Panel views

A panel can occupy a view location, including within nested splits. Drag its header onto a workspace pane; the nearest side of that pane determines where the new split is made. The status bar shows the destination. For more precise placement, select a document view and use the panel’s **⋮ → Dock in view (left/right/top/bottom)** commands. No existing documents are replaced.

Resize the new split with its divider. The panel header’s Swap button exchanges the panel and its paired pane or split. The minus button hides the panel and collapses the split. To move a panel back to a conventional edge or float it, use the header menu or drag it. Showing a hidden panel returns it to its last conventional edge.

Panel operations do not select a different document. Panels remain single instances using the existing active-document context. Panel-containing layouts, including split proportions, are saved with workspace settings. After restarting, the same pane structure is restored using document placeholders; the layout does not reopen previously viewed files.

## Editing

Views of a file share its source and undo/redo history. Their cursor positions, scroll positions and Source view settings are independent. Zoom is shared by views of the same file. Edits, replacements, component commits and external reloads update every view; unchanged equation images are retained.

Inline equation, figure and command edits remain staged until applied. Apply or cancel a staged edit before editing the same file from another pane. Switching to a different document retains staged edits; closing a pane containing a draft asks how to handle it. Editing another file is unaffected.

Assign split shortcuts in [Preferences](../settings.md#keyboard-shortcuts). See [navigation](navigation.md), [external file changes](external-files.md) or [workspace topics](index.md).
