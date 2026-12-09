# Writing with TyX

TyX edits ordinary UTF-8 Typst and Markdown files. Folded equations, figures and configured commands are views of the source; saving introduces no separate document format.

- [Writing and editing](editing/index.md)
- [Markdown editing](editing/markdown.md)
- [Workspace and tools](workspace/index.md)
- [Typst archive projects](workspace/archives.md)
- [Read-only PDF viewing](workspace/pdf.md)
- [Read-only image viewing](workspace/images.md)
- [Preferences and Keyboard shortcuts](settings.md)

For dictionaries and correction menus, see [Spell checking](editing/spelling.md).

## Documentation navigation

Choose a page or heading in the outline, or follow a link in the text. Back, Forward and Contents return to earlier pages. Help is read-only; you can select and copy its text.

## Menus and toolbar

Menus follow the selected theme. F10 opens the application menu; Alt plus a menu's first letter opens that menu. Arrow keys navigate, Enter activates, and Escape or clicking outside dismisses a popup. Typing a label prefix selects matching actions. Long menus scroll with the wheel. Shortcuts are configurable in Preferences.

**View → Show toolbar** toggles the toolbar and remembers the setting. Toolbar buttons can show icons, text or both.

Drag the dotted grip at the left of the main toolbar or open-file tab strip to move it.
Drop onto an existing toolbar row to share that row, or near the top or bottom of
the window to dock on a separate row. Drop elsewhere to float. The tab strip expands
to fill the space left on its row. Dragging a file tab still reorders files.

**View → Lock toolbar location** prevents toolbar movement. The same option and
explicit docking commands are available by right-clicking either grip. Locations,
floating sizes and the shared lock are remembered. Closing a floating toolbar
returns it to the top edge. Hiding the main toolbar preserves its location.


## KDE global menus

On Linux with Tk's X11 backend, including XWayland, Plasma can display the application menu in its Global Menu widget or application-menu title-bar button. Install the optional binding in the Python environment running the editor:

```sh
python -m pip install 'dbus-next>=0.2.3,<0.3'
```

Enable the desktop widget or button in Plasma settings. The local menu bar hides after successful registration and returns if desktop integration becomes unavailable. Popup menus stay local. F10 and Alt shortcuts still work while the bar is hidden. Missing services or bindings leave local menus available; Qt and GTK are not required. A native Wayland Tk backend uses local menus.

The desktop controls the global menu's appearance. Editing commands use the last editor while the desktop panel owns focus; modal dialogs block global actions. The application renews registration after menu actions and file opens to recover from lost desktop menu state.

See [Plasma Window Buttons](workspace/window-buttons.md) for window identity and panel tracking, and [installation](workspace/installation.md) for Linux and Windows launchers and file associations.

## KDE favorite locations

Custom Open, Save and folder dialogs import available local-folder favorites from Plasma's shared Places file. Refresh or F5 rereads bookmarks changed in Dolphin without changing the current folder or filename. Missing or malformed bookmarks leave the normal locations available.

Hidden and application-restricted places are skipped. Only local-folder URLs are supported; KIO virtual locations, remote protocols and device mounting are omitted. Mounted folders bookmarked as local paths work like other folders. Selecting an unavailable folder reports a navigation error.

See the [quality review](quality-review.md) for performance findings and follow-up priorities.
