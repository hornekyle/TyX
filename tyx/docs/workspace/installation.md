# Installing for your user account

Choose **Help → Install** on Linux or Windows. The same `.pyz` works on both.
The dialog first scans the selected Python environment and installation locations.
It reports the detected interpreter, a package/version/status table, and a table
of proposed file and registration changes marked Create, Replace or Unchanged.
Review the tables, then choose **Install** or **Cancel**. Scanning makes no
installation changes. Install remains unavailable until the scan finishes;
changing Python requires a fresh scan. Once installation begins, wait for it to
finish before closing the dialog.

Installation is per user and needs no administrator privileges. The installer
copies a running archive exactly, or packages extracted source with its icons and
help. Preferences and documents are preserved. If an installation file changes
after review, rescan before proceeding.

## Choosing Python

**Python executable** starts with the Python running the editor. Keep it, enter
another executable, or use **Browse**. Virtual environments work without activation:
select `bin/python` on Linux or `Scripts\python.exe` on Windows. Only enter an
executable path, without arguments; spaces and quoted paths are supported.

The scan checks Python and imports Tkinter, Pillow, typst, PyMuPDF,
tkinterdnd2 and tomlkit, plus backports.zstd on Python earlier than 3.14 and
optional dbus-next on Linux. It reports missing packages, failed imports and
versions outside the recommended ranges as warnings. These warnings do not block
installation, and TyX never installs, upgrades or removes Python packages.
Unknown package versions are also allowed. Python 3.10 or later remains the
supported runtime; proceeding with a warning does not guarantee compatibility.
An invalid explicit executable path reports an error without silently choosing
another Python. Keep the selected Python and its packages available at that
location after installing.

If you clear the field, Linux uses system Python (normally `/usr/bin/python3`);
Windows uses the current Python again. On Windows, the launcher prefers
`pythonw.exe` alongside the selected `python.exe` to avoid a console window, using
the same environment's packages. Selecting `pythonw.exe` directly is supported;
its sibling `python.exe` performs the dependency check. Without a windowed sibling,
the selected console interpreter is used.

Equation previews continue to use the Python Typst library directly; no Typst
command-line binary is required for previews.

## Windows installation

The installed files normally are:

- `%LOCALAPPDATA%\TyX\tyx.pyz`
- `%LOCALAPPDATA%\TyX\tyx.ico`
- `%APPDATA%\Microsoft\Windows\Start Menu\Programs\TyX.lnk`

Windows' configured user-folder locations are honored, including redirected Start
menus. Windows PowerShell and Windows Script Host create the native shortcut, with
TyX's explicit Windows application identity shared by the running app and file
handler. The installer checks the interpreter, arguments and identity in the
staged link, verifies them again at the installed destination, and notifies the
Shell about the shortcut and Programs folder. Failure to verify the installed
link is reported as an installation error, rather than success;

no `pywin32` package is needed. If local policy blocks shortcut creation, the
installer reports the failure before changing an existing installation.

Start **TyX** from **Start → All apps** after installing, or search for TyX.
Installation creates an All apps shortcut; Windows does not automatically pin
it to the Start menu's pinned section. The success dialog shows the exact
shortcut location and provides **Open Start-menu folder** to inspect or launch
`TyX.lnk` directly. The launcher uses the
installed archive, so the downloaded copy may be moved or removed. Repeating
Install updates the same paths and chosen Python environment.

The installer registers a `TyX.Document` handler under
`HKEY_CURRENT_USER\Software\Classes`, adds it to `.typ` and `.typz` **Open with**, associates `.typz` with the handler, and registers
its capabilities under `HKEY_CURRENT_USER\Software\TyX` and
`Software\RegisteredApplications`. Existing `.typ` defaults remain intact. Windows can retain an explicit
Default apps choice for `.typz`; select TyX there if needed. To choose
TyX as the default, use **Open with** on a file or Windows
**Settings → Apps → Default apps**. If registration is blocked, the dialog reports
it; the installed Start-menu launcher remains available.

Use **Help → Uninstall** for reviewed removal of installed files and TyX's
registrations. Other applications' handlers and Windows UserChoice selections
are retained. See Uninstalling below.

Windows registration follows Microsoft's [Open with registration guidance](https://learn.microsoft.com/en-us/windows/win32/shell/how-to-include-an-application-on-the-open-with-dialog-box).

## Linux installation

With default XDG directories, the installed files are:

- `~/.local/share/tyx/tyx.pyz`
- `~/.local/share/applications/org.tyx.TyX.desktop`
- `~/.local/share/icons/hicolor/128x128/apps/tyx.png`
- `~/.local/share/mime/packages/org.tyx.TyX.xml`

An absolute `XDG_DATA_HOME` changes the launcher, icon and MIME-registration
locations; the archive stays in `~/.local`. The installer retains virtual
environment symlink paths so their packages are used. MIME/application databases
are refreshed, along with KDE's application cache when available. Missing or
failing cache utilities are reported; install those utilities and repeat Install.

Start **TyX** from the **Office** application menu. The downloaded archive
can then be removed. The launcher accepts multiple selected files in tabs. It
registers `text/vnd.typst` and the older `text/x-typst` alias without changing
their existing defaults. It also registers `.typz` as `application/x-typesetter`,
a subtype of ZIP, and configures project archives to open in TyX. Per-user
`mimeapps.list` and any existing current-desktop overrides are updated only for
that project MIME type; unrelated defaults, comments and fallback applications
are retained. The file-type identifier matches Typesetter for interoperability.
Use KDE **Open With** or **System Settings → File Associations** to change defaults.
Uninstall removes only TyX entries from shared association files, retaining other
applications and comments.

## Uninstalling

Choose **Help → Uninstall**. A read-only scan produces a proposed-work table
listing installed files, TyX registrations and desktop-cache refreshes. Python
packages are marked Keep. Review it, then choose **Uninstall** or **Cancel**.
Files changed after review require a rescan; changed registry values are retained
and reported rather than deleting another application's changes.

All categorized configuration files are included in the removal plan when requested.
Unrelated files in the configuration directory are retained.
Saved preferences are preserved by default. Select **Also remove saved TyX
preferences** to include them in the plan. After removing preferences, automatic
saves in the running instance stay disabled so closing TyX does not recreate the
files. Explicitly applying preferences or reinstalling enables saving again.
Close the running instance after uninstall finishes.

Uninstall removes the installed archive, launcher and icon, plus TyX MIME or
registry entries. Shared association files remain. Python, its packages, user
documents, project archives and downloaded/extracted source copies are retained.
Only empty TyX installation/settings directories are removed.

## External file drops

File-manager drops require tkinterdnd2 in TyX's Python environment:

```sh
python -m pip install tkinterdnd2
```

Source installations install it automatically. It supplies the native TkDND
extension; if that extension cannot load, the editor reports the reason and
continues with normal Open and Add files actions.

See [workspace topics](index.md), [preferences](../settings.md), or [Contents](../instructions.md).
