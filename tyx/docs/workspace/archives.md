# Typst archive projects

Open a `.typz` file through File → Open, Open Recent, or the command line. TyX
validates and extracts the project in the background, then opens the `.typ` file
specified by the root `typst.toml` manifest. No conversion of the source is performed.

## Creating a project

Choose **File → New archive project…** or **New project…** in Archive contents.
Choose an unused `.typz` filename. TyX creates a valid archive containing an empty
`main.typ` and a root `typst.toml` naming it as the entrypoint, then opens the editor.
The normal New command and Ctrl+N still create ordinary Typst documents.

## Archive contents panel

The dockable **Archive contents** panel opens with the project. Reopen it through
View → Panels → Show Archive contents. Its docking position is configurable in
Preferences, and its toggle can be assigned a keyboard shortcut.

Project buttons (**New project**, **Save project**, **Open project**, **Close project**)
are grouped above the tree. File buttons (**Add files**, **New file**, **New folder**,
**Delete file**) are grouped below it. Every button has an action icon. The description spans both control columns
and wraps to the panel width. Panel headers
and edge labels use a bold version of the current interface font.

Expand folders, then double-click a file or select it and press Enter. Typst and
Markdown members open in editable tabs; PDF and image members use their read-only
viewers. Other UTF-8 text assets, such as the manifest, bibliographies and data
files, open as literal source. Unsupported binary assets remain listed and are
preserved on save. The panel includes empty folders and multiple open archives.

Member tabs support the usual switching, reordering and splitting controls. Their
labels include the archive name. Selecting a member tab reveals it in the panel.
Reopening an already-open file selects its existing tab. Recent files record the
archive filename rather than temporary extracted paths.

Select a directory to make it the destination for these actions. Selecting a file
uses its containing directory instead.

- **Add files…:** select existing files, using Ctrl/Shift for multiple selection.
  TyX copies their contents into the selected directory.
- **New file…:** enter a filename, normally ending in `.typ`. TyX creates an empty
  member and opens its normal tab.
- **New folder…:** create an empty directory within the selected directory.
- **Delete file:** remove the selected file or a folder and all its contents, after
  confirmation. Affected open tabs and their unsaved text/drafts are discarded.
- **Rename…:** use the context menu or F2 to rename a file or folder.
- **Save project:** commit pending structure and source changes, including when
  no editable member tab remains. The context menu also offers Save project as….

Imports and moves refuse to overwrite existing members, including names that
would collide on a case-insensitive filesystem. Empty folders survive saving and
reopening, including parent folders whose last file has been moved or removed.
The root manifest must remain named `typst.toml` and cannot be moved or deleted.
The current entrypoint, or a directory containing it, cannot be deleted; edit and
save the manifest to choose another entrypoint first.

## Dragging files and folders

Drag a file or folder onto another directory, or onto the archive root, to move
it within the same project. Dropping onto a file uses that file's parent folder.
The destination is highlighted; pausing over a folder expands it, and dragging
near the tree edges scrolls. Escape cancels the gesture.

A folder move includes its whole subtree. Open member tabs keep their identities,
unsaved text, undo histories and split views. Image and PDF viewers switch to the
new extracted paths. Moving the entrypoint updates its manifest path while
preserving comments and unrelated settings.

Paths inside Typst, Markdown and other source text are not rewritten. Adjust
relative includes or image references when reorganizing their files. Editor Undo
applies to text; structure changes remain pending until Save and can be discarded
by closing the project without saving.

## Saving and closing

**Save** on an editable archive member saves all open editable members and pending
structure changes in one replacement archive. Inline drafts must be finished
first. **Save All** also includes projects whose member tabs have been closed.
Unopened files, unknown metadata and manifest comments/settings are preserved.
Asterisks on the project root and associated tabs mark pending structure changes.
Editing `typst.toml` is permitted, but saving requires its entrypoint to identify
an existing `.typ` member.

**Save As** saves the whole project under another `.typz` filename and continues
editing that copy. The panel's context menu offers **Save project as…** even when
no editable member is active.

If another application changes or removes the original archive, saving is blocked
and your edits remain available. Use Save project as… for a separate copy, or close
the project and reopen the external version. Ordinary Reload from disk operates
on the extracted member; it does not reload the whole archive.

Closing one tab follows normal save/discard rules for its text. The project and
pending structure changes remain available in the panel. **Close project** reviews
all pending source and structure changes together, closes its tabs, and releases
its extracted files. Cancel leaves the project open. Application exit also checks
archive changes, even when all member tabs were already closed.

## Paths, previews and limits

The archive root is the project root, even if the entrypoint lives in a nested
folder. Includes, equation previews and figure previews use this root. Members
retain their relative source locations, and archive previews cannot widen their
root to files outside the extracted project. Markdown image previews likewise
remain inside it. As with ordinary files, previews may depend on installed fonts
and Typst packages; the archive does not automatically install these resources.

Build archives using a **python-typst (PDF tab)** configuration or **Build → Build
archive**. Builds save the project, use its manifest entrypoint
and fixed archive root, then open a temporary PDF in an ordinary read-only tab.
Repeated builds refresh that tab; the PDF is not inserted into the archive.
Set optional **Archive Typst CLI arguments** in the selected build configuration
to compile with the installed Typst CLI instead of python-typst, while retaining
this workflow. External shell build commands remain unavailable for archive
members. Extract to a permanent folder to use an external workflow. See [building documents](build.md).

Readers support Stored and Zstandard ZIP entries; saved archives use Stored.
TyX rejects malformed manifests, unsafe or conflicting paths, encrypted entries,
symbolic links and special files. Limits are 1 GiB for the source archive, 512 MiB
for expanded contents and 20,000 members; literal text tabs are limited to 16 MiB.

Archive support needs `tomlkit`, plus `backports.zstd` on Python 3.10–3.13:

```sh
python -m pip install tomlkit "backports.zstd; python_version < '3.14'"
```

Python 3.14 and later use the standard ZIP/Zstandard implementation. Missing
archive dependencies do not prevent ordinary file editing; opening an archive
explains what to install. The source distribution declares these dependencies.

The format follows the [Typst Project Container Format](https://codeberg.org/haydn/typesetter/src/branch/main/docs/typst-project-container-format.md).

## External file drops and icons

Folders appear before files at every level; each group is sorted alphabetically
without regard to case. Archive contents displays distinct icons for folders, Typst sources, Markdown,
LyX, PDFs, images, project archives and other files. Icons are reused when the tree
refreshes.

Drag files from an external file manager onto an editor pane to open normal tabs
in that pane. Drop multiple files together to open them in order. Drop files onto
an archive folder to copy them into it; dropping on a file uses its parent folder.
Dropping on the panel's blank area uses its selected folder or active project.
This works with docked and floating Archive contents panels. External originals
are retained. Imports are staged until Save project and reject duplicate names
without replacing existing members or partially importing a batch. Directory
drops are rejected; create folders in Archive contents and drop files into them.

External drops require `tkinterdnd2>=0.7,<0.8` in the Python environment running
TyX. The existing internal tree gesture still moves members within one archive.
The native file-drop handshake returns before opening files or showing import
errors. A missing or unavailable native extension disables external drops and
reports the reason in the status bar; normal file and archive actions still work.

## File-manager association

Run **Help → Install** after updating TyX to register `.typz` project archives.
Linux installation registers their MIME type and makes TyX the project default;
Windows installation registers the extension, MIME content type and open command.
Existing `.typ` defaults are retained.


Archive saves flush the completed temporary ZIP using a writable handle before
atomic replacement. This also applies to the save performed before a native archive
build and avoids Windows rejecting a flush of a read-only descriptor. Genuine
flush failures still abort replacement and retain the existing archive and edits.
