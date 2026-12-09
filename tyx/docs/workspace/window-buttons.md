# Plasma Window Buttons

TyX publishes normal X11/XWayland identity hints and preserves its KDE global-menu focus workaround. An optional repair also addresses a tracking gap in compatible `org.kde.windowbuttons` widgets: delegates that are already active when created can be missed by an activation-change-only tracker. The repair resynchronizes on model/delegate events without polling. A live KWin session is still needed to confirm whether this is the cause on your desktop.

Run `python TyX-0.21.1.pyz --repair-window-buttons` in a terminal for a dry run. Add `--apply` to install the repair after the tracker is recognized. Use `--window-buttons-path /path/to/package` to select a package explicitly. Unsupported layouts are refused. A system widget is copied to a user-local override; an existing matching user-local widget is backed up and updated atomically. The command prints the backup path. Normal application startup does not modify Plasma.

Reload the widget or restart your Plasma session when convenient after applying. Plasma is never restarted automatically. To revert, copy the printed backup over `contents/ui/PlasmaTasksModel.qml` and reload. A newly created user-local override can instead be removed to restore the system widget.

See [workspace topics](index.md) or [Contents](../instructions.md).
