# Preferences

Open **Edit → Preferences** to configure persistent application settings. Apply saves without closing; OK saves and closes; Cancel discards unapplied changes.

## Appearance

The default TyX theme provides compact, classic controls inspired by LyX. Choose it, another detected Tk theme, or bundled BeOS, Irixium, Plastik, QNX or KDE Plasma. Configure toolbar icons/text and visibility, default document zoom, Tab width and recent-file history.

Zoom ranges from 30% to 400% in 10% steps. The status-bar slider and Ctrl+wheel change a document's current zoom. Tab width is 1–16 em, including fractions, and defaults to 2 em. An em equals the displayed font size, independent of its space width. Tabs, indentation actions and wrapped list indentation share this setting.

Recent files to remember controls **File → Open Recent** (0–100, default 10). Reducing it trims history immediately. Zero clears remembered files, disables the submenu and stops recording files; increasing it starts a new history.

## Rendering

In **Build**, set **Render threads** from 1 to 64 (default 4). Apply saves the setting for future sessions and changes the renderer after its current batch finishes. Existing previews and queued work are retained. A command-line `--render-threads` option overrides the saved count for that launch; applying preferences saves the count shown in the dialog.

## Colors

Select an element in Colors, then enter `#rrggbb` or use Choose. Swatches and sample text preview pending changes. Default for element resets one color; Restore all defaults resets the palette, including the parchment background.

Default accents follow Matplotlib's Tableau 10 sequence: blue raw text and links, red commands and spelling, purple labels/references, and green list markers/definition terms. Comparison backgrounds distinguish editor-only and disk-only lines with stronger blue and orange tints. Customized colors are preserved.

The **Comment** style controls the color of `//` line comments and `/* ... */` block comments, including nested and unfinished block comments. Comments default to gray and use the configured raw-text monospace font, overriding enclosing command or markup styles. The style applies in writing/source views, folded previews and open component fields.

Colors cover text, background, cursor, selections, borders, source decorations, spelling, line numbers, folded elements, equation images and help. Command formatting includes complete Typst `for` expressions, from the keyword through the closing code or content block; following prose keeps its normal styling. Changes apply to open document and recursive editors without changing source or undo history. Equation image color changes schedule background renders; other colors preserve images. Application controls and build output follow the Tk theme separately.

## Fonts

Configure heading, body, raw and math fonts with family, point size, bold and italic. Defaults are sans headings, serif body and mono raw text. Generic names select suitable installed fonts; raw choices are restricted to monospaced families. Font sizes follow zoom.

The raw font also styles commands and equation/argument source fields. Inline and block raw text override surrounding decoration, including definition terms; selection colors still apply. Their colors are independently configurable.

Math controls rendered previews. Choose an installed OpenType math font or Typst's bundled New Computer Modern Math default (11 pt). A family name can be typed if absent from the list. Applying math changes rerenders equations at the current zoom without scaling existing bitmaps or changing source.

## Keyboard shortcuts

Use **Search** to filter actions by name or assigned keys as you type, ignoring case. **Clear** restores the full list. Filtering preserves pending edits, and hidden bindings are still saved and checked for conflicts.

Select an action, enter Tk sequences such as `<Control-s>` or `<F5>`, click Set, then Apply or OK. Separate alternatives with semicolons; an empty field disables an action. Conflicts in the same context are rejected. Restore defaults resets pending shortcut values.

Panel shortcuts toggle visibility: **F8** for document outline, **F4** for build output, and **F9** for labels/references. These and **Toggle find and replace panel** are configurable in Keyboard shortcuts. **Ctrl+F** continues to open and focus Find. Panel shortcuts also work inside floating panels.

Both navigation panels include **Collapse all** below the tree to close every nested branch. Collapsed state is retained when the trees refresh.

Keypad Enter and the main Enter key are equivalent, including modifiers such as
Ctrl+Enter. A shortcut configured with Return or KP_Enter applies to both keys.

Shortcuts cover application, editing, component, completion, file-dialog and help actions. Menu labels reflect them. Completion bindings take priority while its popup is visible; component bindings apply during component editing.

## Spelling

Enable spelling and choose a detected dictionary. The toolbar toggle uses the same saved setting. See [spell checking](editing/spelling.md) for dictionaries, exclusions and corrections.

## Inline commands

Enter command names without `#`, one per line. Configured commands expose their arguments and content body. See [figures and commands](editing/figures.md).

## Build and panels

The **Build** tab starts with a list of named configurations. New, Duplicate,
Rename and Delete manage the list; Apply saves every configuration and activates
the selected one. Each retains the build method, shell command and working
directory, root directory, optional archive Typst arguments, preview switches
and render-thread count. Existing
settings migrate to **Default**. Use the toolbar dropdown beside Build or the
radio selection under **Build → Configuration** to switch configurations.

**Shell command** runs an external command in its configured working directory.
**python-typst (PDF tab)** compiles a Typst source or archive and opens a temporary
PDF tab. **Root directory (native builds and previews)** controls native loose-file
builds and figure/table or inline-command previews. Both directories accept
absolute paths or paths relative to the document's folder; `.` or blank uses
that folder. Environment variables and `~` are expanded. Choose a root containing
the source and dependencies. Changing the root refreshes previews while retaining
images until replacements arrive. Changing only the shell working directory does
not rerender them. Archive builds always use their manifest entrypoint and archive
root, independently of configured directories. **Archive Typst CLI arguments
(optional)** passes extra options to the installed Typst executable for archive
PDF builds only. Leave this field blank to retain python-typst.
See [builds](workspace/build.md).

**Render figure and table bodies** and **Render inline-command bodies** are
independent switches in Build, both enabled by default. Apply updates open views
immediately. Disabled bodies show their recursive read-only source, without a
body-image request or preview error. Clicking still opens the component editor;
equation previews remain enabled.

Panels selects docking positions, including **view** for a split to the right of
the active document pane. Use the panel header to dock on other sides. Panel
dimensions, ordering, floating geometry and panel-containing split layouts are remembered;
hiding a panel retains its last conventional edge. Click its edge-bar tab to
show or hide it.
See [navigation](workspace/navigation.md).

## Themes

**KDE Plasma** follows the applied desktop colors and interface font automatically, without Qt or Union. **Irixium** is an embedded Tk interpretation of the [Irixium KDE/Kvantum theme](https://www.opencode.net/phob1an/irixium), with gray beveled controls, teal input fields, red check marks and yellow diamond radio buttons. **BeOS** provides the bundled classic desktop appearance. **Plastik** uses the classic KDE style with pale gray controls and blue selection. **QNX** recalls the classic Photon interface with square gray bevels, cross-mark checkboxes and muted selection. These are original ttk interpretations; neither Qt nor a QNX runtime is required. None requires an external theme installation.

Interface widgets resize with the theme font. Preferences tabs move to the left edge when the horizontal strip would exceed the screen. Document colors/fonts remain independently configured. Build output follows the theme's standard text-field colors while docked or floating.

Return to [Contents](instructions.md).

## Settings location

Settings are grouped into JSON files in one per-user directory:

- Linux: `~/.config/tyx/` (respecting `XDG_CONFIG_HOME`).
- Windows: `%APPDATA%/TyX/`.
- macOS: `~/Library/Application Support/TyX/`.
- `TYX_CONFIG_DIR` overrides this directory on every platform.

| File | Contents |
| --- | --- |
| `preferences.json` | Application theme and toolbar appearance/visibility |
| `editor-colors.json` | All editor colors and legacy background compatibility value |
| `fonts.json` | Heading, body, raw and equation font settings |
| `editing.json` | Tab width/unit and selection-wrapping bracket pairs |
| `inline-commands.json` | Configured inline command names |
| `shortcuts.json` | Keyboard bindings and shortcut migration markers |
| `build.json` | Named build configurations, active configuration, build/render options |
| `workspace.json` | Default zoom, panel sizes/docking/order, panel-containing split layouts, toolbar locations/lock and recent files |
| `spelling.json` | Spell-check toggle and dictionary language |

Preferences → **Configuration Files** lists the full locations and saved/missing
status of these files. Select a row to inspect that file's saved contents in the
read-only viewer. Unsaved dialog edits are not shown there. Returning to the tab
or applying changes refreshes the inventory and selected file. Missing files show
an explanation; the viewer does not create files.

Existing combined `preferences.json` files load automatically. Their settings
move into the category files on the next successful save; merely loading them
does not rewrite them. Category files take precedence for their own keys. Saves
skip unchanged files, stage all replacements before committing them, and restore
the previous files if a replacement fails. A malformed category falls back to
legacy/default values for that category without discarding other files.

Use the category-selecting ZIP export below for a portable backup; copy
all category files together if backing up the directory manually.



Equation colors under Colors are independent: Inline equation background,
Display equation background, Inline equation border and Display equation border.
Background changes update rendered images and their surrounding surfaces;
border-only changes recolor existing boxes without rendering the image again.
New profiles use Light Parchment backgrounds and Dark Parchment borders.


The Colors page groups settings under Editor, Selection, Text and markup,
Equations, Inline elements, Line numbers, Spelling, Help and Comparison. Expand
or collapse categories to find an element. Category headers are not color values;
select an element to edit it or restore its default.

The larger example beside the tree is scrollable and previews every color role.
It includes rendered inline and display equations, a folded inline command,
raw text, spelling, selections, line numbers, help and comparison highlights.
Draft changes update only the example. Apply commits them to the application;
Cancel leaves the document palette unchanged.


## Choosing a color

Choose opens a palette with Standard, Light and Dark columns for each named
color. Light mixes the standard color with 65 percent white; Dark mixes it with
35 percent black. Black cannot become darker and white cannot become lighter.
Swatch buttons show only a color box, with a black border so white stays visible.

Fine adjustments use Hue (0–360 degrees), Saturation (0–100 percent) and Value
(0–100 percent). Readouts show the current values. Entering a hexadecimal color
updates the sliders; moving a slider updates the hexadecimal value and preview.
The sliders preserve hue and saturation while Value is zero, allowing the color
to return when brightness increases. OK returns the selected color to Preferences;
Cancel discards the chooser's changes. Apply in Preferences saves them.


## Default palette

Every default editor color is one of the chooser's Standard, Light or Dark
swatches. Editor, folded-element and inline/display-equation backgrounds use
Light Parchment, as does text on an active selection. Editing borders, including
focused editors, folded elements and both equation types, use Dark Parchment.
The line-number margin and help-code background use Standard Parchment for a
subtle distinction. Comparison highlights use Light Blue and Light Orange.

Saved custom colors are preserved. To adopt the complete new default palette,
choose Restore all defaults in Colors, then Apply. Default for element restores
just the selected role.


## Exporting and importing settings

The **Colors** tab has **Export color scheme…** and **Import color scheme…**
buttons. Export writes the current draft palette, including changes not yet
applied, to a JSON file. Import updates the draft palette and live example.
Choose Apply or OK to save it; Cancel discards the imported colors.

The **Configuration Files** tab has **Export settings…** and
**Import settings…** buttons above the file inventory and read-only viewer.

Export first opens a category checklist: one category per configuration file,
all selected by default. **Select all** selects or clears the entire list.
Choose at least one category and press **Continue…**, then choose a destination
ZIP file. The archive contains only the selected configuration JSON files at its
root. Export captures saved settings; apply pending preferences before exporting
to include them. Defaults are included for files not yet created.

Import first asks for a settings ZIP. It then lists only the recognized
categories present in that archive, selected by default. Use the checkboxes or
**Select all**, then press **Import** to stage the selected categories in
Preferences. Unselected categories and their pending dialog edits are preserved.
Cancelling either the file dialog or category checklist changes nothing.

Choose Apply or OK in Preferences to save and activate staged imports. Cancel
in Preferences discards them. Import reads JSON configuration files directly
from the ZIP without extracting files or copying arbitrary archive entries.
Archives may contain configuration files at the root or inside a wrapping folder;
duplicate category files and malformed/oversized inputs are rejected. Complete
settings transfer uses ZIP; the separate Colors controls continue to use color
scheme JSON files.

Settings backups contain no documents or installed packages. Paths, fonts, themes
and dictionaries may depend on the machine; choose available alternatives before
applying if necessary.


## Resetting the configuration

In **Configuration Files**, **Reset all settings…** sits beside Export settings
and Import settings. An **Are you sure?** dialog defaults to No. Confirming Yes
immediately saves and applies the initial defaults to all nine configuration
files, replacing pending preferences as well. It clears every named build
configuration, inline command and recent-file entry, and resets appearance,
colors, fonts, editing, shortcuts, rendering, spelling, panels and toolbar layout.
This action does not wait for Apply or OK and cannot be undone through Cancel.
Export a settings ZIP first if you may want to restore the configuration.

Documents stay open with their contents and undo histories intact. Apply or
cancel open inline component edits before resetting when an inline command list
is configured. New installations and reset configurations have an empty named
build list. Default build/render options remain available without a named
configuration; New or Duplicate in Build creates a named configuration. Deleting
the last named configuration also leaves the list empty.
