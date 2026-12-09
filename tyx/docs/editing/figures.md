# Figures and commands

Insert a figure using **Insert → Figure object**, then click it to edit its caption, body, label and other arguments. Figures have the form:

```typst
#figure(caption: [A caption], placement: top)[
  #image("plot.png")
] <fig-plot>
```

Caption and body fields support recursive component folding. Their indentation is
handled transparently. Folded figures, including figure-wrapped tables, show the
caption above an image rendered from just the body. Click the image, caption, or
command indicator to open the existing editor.

The label entry has its own labelled frame below the content fields. The bottom
row contains the editor description, **Source view**, **Apply** and **Cancel**.
Source view switches the caption and body together without changing their source.
Finish any nested component edit before switching. Caption/body fields use the
main toolbar, menus and keyboard shortcuts for inserting equations, figures and
references; they have no separate insertion toolbar.

Figure and custom-command body previews use **Preferences → Build → Root directory (native builds and previews)** as their Typst
root. A relative directory is resolved from the document's folder (or the current
working directory for an unsaved document), using the same path rules as builds. The preview root is saved independently of
the build working directory. New settings default to `.`; upgrading from 0.20.18
retains the previously used build directory as the initial preview root. Assets and
imports must be accessible inside that root. The virtual preview stays beside the
open document: relative paths resolve from the document's folder, while paths
starting with `/` resolve from the preview root. For example, with root `Project/`
and document `Project/Notes/main.typ`, `../Assets/plot.png` resolves to
`Project/Assets/plot.png`. Imported modules resolve their own relative dependencies
from their own folders. Unsaved documents use the preview root as their source
folder. A root excluding the open document produces a short explanatory error.

All imports preceding the block are
copied in source order; imports after it, the outer command call, caption/arguments/label, and
surrounding document code are excluded. Local variables defined outside the body
are not copied unless provided by an import.

Rendering runs in the background and returns PNG bytes directly from the Python
Typst library. Zoom changes render at the target resolution. Ordinary prose edits
preserve unchanged images. Visible figure boxes resize to fit images as they arrive,
including replacement images of different heights. If rendering fails, a short gray message appears below
the body; its source display or last successful image remains available. The
**View → Refresh equation images** command also refreshes figure and command previews, useful
when an imported module or asset changes on disk.

Configured custom commands use the same body previews. Their argument code stays
in the upper partition; only the body is rendered, without applying the outer
command or evaluating its arguments. Click the image to edit arguments, body,
and label. On errors the recursive read-only source remains available.

To show folded source instead of body images, turn off **Render figure and table
bodies** or **Render inline-command bodies** in **Preferences → Build**. These
independent settings are saved, default to enabled, and apply to open views.
Click-to-edit and nested equation previews remain available.

## Custom commands

Add custom command names without `#` under **Preferences → Inline commands**, one per line. Configured commands expose their complete argument list and body. Leaving the argument field empty omits parentheses in the saved source.

See [writing topics](index.md), [keyboard shortcuts](../settings.md#keyboard-shortcuts), or [Contents](../instructions.md).

Right-click a labeled figure and choose **Copy Reference** to copy `@figure-label`
without unfolding it or changing source. Unlabeled figures omit this action.

## Editor size

Open component editors grow and shrink with their displayed contents, including wrapped text and nested equations or blocks. Caption, body, argument and equation-source fields leave about one blank line below the content and use the document’s scrolling rather than internal scrollbars. Resizing the window or changing zoom refits the fields.


## Insert a configured inline command

Use **Insert → Inline commands** or the main toolbar's **Inline command** button
to open a menu of the names
configured in Preferences → Inline commands. Selecting a command inserts
`#name()[]` with empty arguments and body at the current cursor. A selection is
replaced, and the insertion is one undo step. This also works within staged
caption/body editors and raw argument fields without applying their parent.
The menu refreshes when opened, so preference changes take effect immediately.
An empty command list shows a disabled message. The button follows the existing
Icons, Text or Both toolbar display setting.


Folded figures show their label beside `#figure` on the header line, using the
configured label color. Figures without labels show only `#figure`. This display
does not change the document source or label placement in source view.
