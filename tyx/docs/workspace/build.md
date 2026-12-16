# Building documents

## Named configurations

Manage configurations in **Preferences → Build**. The list at the top supports
New, Duplicate, Rename and Delete. Each configuration stores its build method,
shell command, working directory, root directory, optional archive CLI arguments,
preview rendering switches and render-thread count. Apply saves all
configuration edits and makes the selected configuration active; Cancel discards
them. Existing legacy build settings become a configuration named **Default**.
New installations start with an empty named list; default rendering options are
available without a named configuration. Deleting the last configuration leaves
the list empty.

The dropdown beside the main toolbar's Build button and **Build → Configuration**
select the same active configuration. Selection is remembered and immediately
applies its preview options. Switching during a build affects future builds;
the running build keeps the settings with which it started.

## Build methods and directories

Choose **Shell command** to run an external tool. Example:

```text
typst compile {file}
```

Command placeholders `{file}`, `{name}`, `{stem}` and `{directory}` are shell
quoted automatically. **Working directory (shell builds)** controls where the
command runs. The command requires its own executable, such as the Typst CLI.

Choose **python-typst (PDF tab)** to compile a saved Typst source or a `.typz`
project using the installed Python Typst library by default. No Typst CLI is needed
when archive CLI arguments are blank. For ordinary sources, **Root directory (native builds and previews)** defines the
compiler root; it must contain the source and its dependencies. Working directory
and shell command are retained but are unused by this method.

Relative directory settings use the source document's folder; absolute paths,
`~` and environment variables work too. `.` or blank uses that folder. The root
also controls figure/table and inline-command previews. Changing only the shell
working directory does not rerender previews.

## Archive builds and PDF tabs

For `.typz` projects, native builds always use the manifest's entrypoint and the
archive root, including entrypoints in nested folders. Profile directory settings
do not override archive paths. Open edits and structural changes in that project
are saved first; the compiler then extracts an independent snapshot. Closing the
archive's tabs does not interrupt compilation.

Select a python-typst configuration and press **Build** or **F5**. Alternatively,
**Build → Build archive** builds the active archive regardless of the selected
configuration's method. Arbitrary shell commands for archive members are still
unavailable.

To pass command-line options, set **Archive Typst CLI arguments (optional)** in
the selected build configuration. For example:

```text
--input edition=draft --input "title=My report" --pages 1-3
```

A blank field continues to use python-typst. When the field contains arguments,
TyX instead runs the installed `typst compile` executable from PATH. Supply
only the extra options, not the executable, subcommand, input filename or output
filename. TyX supplies those automatically, as well as the archive root and PDF
format. `--root`, `--format` (including `-f`), and `--open` are reserved.
Shell-style single or double quotes preserve values with spaces; no shell
expansion occurs. Relative CLI paths are resolved in the temporary extracted
archive root. Use absolute paths for external resources; on Windows, quote
paths with spaces and use forward slashes. The available flags depend on your
installed Typst version (`typst compile --help`). These options affect archive
builds only, not ordinary source builds or editor previews.

Successful native builds open a read-only PDF tab with the usual navigation,
zoom, outline and split-view controls. The PDF is kept in temporary storage until
TyX closes and is not added to the archive or recent-file history. The same source
and configuration reuse the same PDF tab on subsequent builds, retaining its
view options. If the PDF is already displayed in a pane, it refreshes there
without changing the active pane or its document. Build also works from this generated PDF tab, using its original
source. Save a copy separately if you need a permanent PDF. Compiler errors leave
the previous successful PDF intact and appear in Build output with source locations,
excerpts and include traces. Archive diagnostic paths are relative to the project root.

## Progress and previews

**Build** or **F5** saves changes and starts work in the background. The dockable
Build output panel shows output and errors. Open it with **View → Panels → Show
Build output** or **F4**; **Build → Stop build** or its Stop
button cancels the active build. Both native library and archive CLI compilation
run outside the editor process, keeping the editor responsive. During a CLI
build, Stop terminates the compiler or prevents its launch if archive extraction
is still underway. On Linux, stopping a shell build requests
termination and then force-stops remaining processes in its process group.

**Render threads** sets preview concurrency from 1 to 64, with a default of 4.
Changing configurations or applying preferences switches workers after the
current batch finishes, preserving existing previews and queued work. This count
controls previews independently of the build's compiler. Equation previews also
use the Python Typst library independently of the selected build method.

See [preferences](../settings.md), [archives](archives.md) or [Contents](../instructions.md).
