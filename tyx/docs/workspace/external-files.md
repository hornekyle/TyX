# External file changes

Saved documents and literal included files are checked in the background, normally about once per second. A changed file gets a notice above its editor and a `[disk]` marker in its title. Your editor contents and staged equation/figure/command drafts stay intact. **Keep Editing** hides the notice; it retains the pending change and does not authorize overwriting the disk version.

## Review and merge

Use **Review / Merge** in the notice, or **File → Review Disk Version**. The Compare tab shows editor and disk source side by side. Common lines keep the normal background. Lines unique to the editor or disk version have separate background colors, configurable in [Preferences → Colors](../settings.md#colors). By default these are stronger blue for editor-only lines and orange for disk-only lines. A margin **+N** marker indicates where N lines from the other version are missing; its color identifies that other version. Replaced sections can have markers in both panes. The markers are decorations and are excluded from copied text.

Scrolling either pane moves the other to align a visible common line, preferring matches nearest the center. When no common line is visible, scrolling follows the relative position within the changed section. At the beginning or end of a file, alignment is limited by the available scrolling space. Scrollbars, mouse wheels and keyboard scrolling are linked. Horizontal scrolling remains independent.

The Changes list shows each instance, including automatically combined changes and unresolved conflicts. Select a row, then use the **Keep editor** or **Keep disk** button below the list. The table contains only Change, Editor / disk lines, and Current result. Contiguous changes form one instance; common source separates instances. Click a row to navigate to its source lines. The Current result column shows Editor, Disk, Automatic mix, Unresolved, or Manual edit. Choices replace only that region in Merge and preserve edits elsewhere. An empty alternative deletes the region. Choices are undoable in the Merge field. If manual edits span several regions, resolve that overlap directly in Merge.

Last saved shows their common baseline. Merge combines independent line edits and marks overlapping edits with Editor, Last saved and Disk alternatives. Edit the result and remove the conflict markers, then select **Use Merged Text**. Applying changes the editor only. Save writes the result after a disk-conflict check.

If the disk changes again while reviewing, applying is blocked and the merged text stays in the window. **Refresh Disk** combines the current merge with the newer disk version, retaining manual edits and marking any new conflicts. Cancel closes the review without changing your document. Normal Enter inserts a newline in the Merge field; it does not accept the dialog.

## Reload, deletion and saving

**Reload from Disk** replaces the editor with the latest disk text. Unsaved changes require confirmation; Undo can restore the previous editor text. Apply or cancel an open inline draft before reloading or merging. Cursor offset, scroll position, source-view setting and document zoom are retained where possible. Reviewed disk BOM and newline conventions are used for later saves.

Deleted or moved files leave your buffer intact. Use **Save As** for another location or confirm **Recreate File** to recreate a missing file from the editor contents. A file that reappears or changes again is protected from an outdated recreation/save action. Unreadable files and invalid UTF-8 produce notices and can be retried after access/content is restored.

Unopened includes update their cached source and reference/outline entries. Included files open in tabs retain their local edits and use the same review workflow. File review/reload shortcuts can be assigned in Preferences. See [navigation](navigation.md), [workspace topics](index.md) or [Contents](../instructions.md).

The merged text stays editable during disk verification. Applying uses the latest
text and checks conflict markers again. Closing the document closes its review and
cancels pending review callbacks; no delayed merge is applied to a closed file.
