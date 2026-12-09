# Equations

Click an equation, or use **F2** at its location, to edit its source. The editor description and Apply/Cancel buttons share the bottom row. **Ctrl+Enter** applies the staged edit; **Escape** cancels it. Type a backslash followed by a letter to open Unicode symbol completion. Continue typing to filter the list, select a suggestion with the arrow keys and accept with Tab or Enter. Display equations occupy a full editor line in both folded previews and open
editors, including captions and bodies. Preceding and following prose wraps onto
its own display lines without adding newlines to the source. Resizing updates
the equation container while preserving the cached image. Inline equations stay
compact. Display equation images are left aligned across the full available
editor width, including nested previews. A thin border encloses the entire box.
Preferences → Colors provides separate background and border colors for inline
and display equations. The selected background colors both the rendered image
and the remainder of its box. Changes update existing previews and equation
drafts immediately. Older saved equation backgrounds initialize the new display
background once; after that the two preferences remain independent.

Insert Equation creates empty `$$` and places the cursor between the delimiters. **Ctrl+M** inserts an inline equation and opens the compact editor; **Ctrl+E** opens the display-equation editor. Both shortcuts can be changed in Preferences → Keyboard shortcuts. Add whitespace inside the delimiters when you want Typst display math.

## Rendering and references

Rendering uses the native Typst Python library in a bounded pool of four threads inside a background process. The process keeps the interface responsive even when a native binding holds Python’s GIL. The native font collection is shared across renders; changing font preferences still rerenders equations. Newly installed system fonts are picked up after restarting TyX. Choose **Build → Render threads** in Preferences to save the thread count (default four). The `--render-threads` launch option can override it for one session. Equations retain their images while surrounding prose changes. Rendering resolution follows the document zoom. Referenced equations need Typst numbering, for example:

```typst
#set math.equation(numbering: "(1)")
$ E = m c^2 $ <eq-energy>
See @eq-energy.
```

See [writing topics](index.md), [keyboard shortcuts](../settings.md#keyboard-shortcuts), or [Contents](../instructions.md).

## Editor size

Open component editors grow and shrink with their displayed contents, including wrapped text and nested equations or blocks. Caption, body, argument and equation-source fields leave about one blank line below the content and use the document’s scrolling rather than internal scrollbars. Resizing the window or changing zoom refits the fields.
