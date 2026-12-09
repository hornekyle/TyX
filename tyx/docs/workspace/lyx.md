# LyX import and inspection

Use **File → Import LyX…** to select a native `.lyx` document. The regular
**Open…** dialog also accepts LyX files, as do command-line document arguments.
The result opens as an unsaved Typst document. Existing documents and inline
drafts remain in their tabs. Importing never writes to the source file.

The imported tab is marked with its proposed `.typ` name and “imported”. Save
asks for a Typst destination and defaults to the original folder. The original
LyX path cannot be selected as the save destination. Relative image paths remain
relative: save beside the original, or adjust paths/copy assets if saving in a
different folder. Assets are not copied or loaded during conversion.

## Basic conversion

| LyX content | Typst output |
| --- | --- |
| Standard / Plain Layout | Paragraph text |
| Part, Chapter, Section and subordinate headings | Heading markup, with section depth adjusted for chapter-based documents |
| Itemize / Enumerate, including deeper levels | `- item` / `+ item` with nested indentation |
| Description, Labeling, Definition, Define | `/ Term: description` |
| Bold / italic font changes | `*bold*` / `_italic_` |
| Graphics / standalone LaTeX `\includegraphics` | `#image("path", ...)` |
| Custom layouts / Flex environments | `#environment-name(arguments)[body]` |
| Math / FormulaMacro | Native Typst math with Unicode symbols; declarative math macros expand |
| Front matter, including title, author, date and abstract | Discarded |
| Native labels and references / standalone LaTeX equivalents | `<label>` and `@label` |
| Other raw LaTeX / unmapped commands and insets | Comments for later work |
| Floats, wrapped floats and tables | Standard TyX figures / editable table declarations |

Custom names retain their case; spaces and punctuation become hyphens where
needed to form a Typst identifier. Native Argument insets become positional
content arguments. No local layout definitions, LaTeX names, macros, styling or
custom function implementations are inferred. Define those functions in Typst
before building the imported document.

Image paths are quoted as strings. Common width/height dimensions and relative
widths are mapped. Standalone raw `\includegraphics` commands are recognized;
more complex raw LaTeX remains commented. Unmapped image options and unfamiliar table properties are
retained in compact comments and produce warnings in the imported source.
Header settings, modules, preambles, local layouts and front matter are discarded
entirely. Preamble macro definitions do not participate in math conversion. Beyond bold and
italic, native font and paragraph styling is not reproduced in this basic stage.

Math is translated into native Typst equations with normal editing and previews.
Unsupported expressions are retained as comments with warnings. See the
[math translation guide](lyx-math.md) for the supported notation, macro handling
and numbering details. This importer requires structurally valid
UTF-8 input; malformed files are rejected with source-line diagnostics before
creating or replacing an editor document. Plain and gzip-compressed LyX are
accepted. Saving writes Typst, with no LyX round-trip mode.

## Command-line conversion

Use the installed command, executable zipapp, or source module:

```sh
tyx --import input.lyx --output output.typ
./TyX-0.57.2.pyz --import input.lyx --output output.typ
python -m tyx --import input.lyx --output output.typ
```

An executable renamed to `tyx` also accepts
`./tyx --import lyx_file --output typ_file`. Both filenames are explicit;
`--output` is required. Quote paths containing spaces. Conversion uses the same
rules as GUI import and supports plain or gzip-compressed LyX. No GUI, display,
Typst compiler or PythonTeX execution is needed.

The output directory must exist. Existing output is replaced atomically only
after successful conversion. Output may not be the original input, including
symbolic/hard-link aliases. Relative asset paths are retained; assets are not
copied, so account for them when choosing a different output directory.
Conversion warnings appear on standard error and remain in the imported source.
Exit status is 0 for successful conversion (including warnings), 1 for input or
output failure, and 2 for invalid/incompatible options. Import cannot be combined
with inspection, GUI file arguments or repair actions.

## Inset setting cleanup

Import discards open/collapsed state, graphics editor scale/display/grouping,
box layout settings and redundant defaults such as zero image rotation. Mapped
image filenames and dimensions appear once in the native Typst command. Only
remaining unmapped options appear in its comment.

Tables retain their converted cell contents once. Routine alignment, borders,
widths, header/footer settings and other native presentation fields are discarded.
Merged cells become separate grid cells, retaining every stored cell's contents;
this is reported as an informational finding. Unfamiliar properties remain a
short comment with source lines. Ordinary tables need no formatting warning or
second native copy.

Filtering uses the parsed metadata context. Identical words inside paragraph
text and raw LaTeX/code remain untouched by setting cleanup. Math translation
is a separate pass over complete formula payloads. Unknown inset properties are
retained for later work. The source file and structural inspection tree retain
all original settings.

## Floats as standard TyX figures

All native Float and Wrap insets, including custom float types, become:

```typst
#figure(caption: [Caption text])[
	Body content
] <fig:label>
```

The caption is always a literal content field, including `caption: []` when no
caption was supplied. The body uses a trailing content block. A valid native
float label becomes the trailing Typst label. This is the same structure used
by TyX's normal figure editor, with separate caption, body and label fields.

Position, placement, wrapping, width and sideways settings of the float are
ignored. The converted body retains images, paragraphs, math and imported table
declarations. Image arguments follow the existing image conversion rules.
Table floats are recognized as tables even when their body begins with the
four table setup declarations.

Nested floats own their own captions and labels. Labels in captions, directly
in the float body, or immediately following the float in its paragraph are
associated with that float. Multiple owned captions are combined rather than
lost. A TyX figure has one canonical label: additional or invalid labels remain
comments with a warning. Standalone captions outside floats retain their text.

### Note-wrapped floats and external plots

Native Note wrappers become `#note()[body]` environments, including Comment
and Greyedout subtypes. Their text, math and nested floats follow ordinary
conversion and retain their original order and nesting. Display settings are
discarded. No `note` function definition is generated: supply it in your Typst
code. Math macros inside a Note are available in its body and nested notes,
but do not escape its scope. Nested figures retain their captions and labels.

External TikZ insets with PGF, TikZ or TeX filenames use matching `.svg` companion
paths in native `#image(...)` calls. The original source filename remains in a
comment and a warning states that the companion was neither generated nor
verified. Supply those SVG assets separately; importing does not run TikZ.
External insets already pointing to SVG/PNG/JPEG/GIF/WebP use their existing paths.
Labels outside floats also become native `<label>` markers, including on
headings and equations. All supported reference variants (`ref`, `eqref`,
`formatted`, `vref`, `prettyref`, `pageref`, `vpageref`, `labelonlyref`) become
native `@label` markup. Standalone raw LaTeX and math references follow the same
rule. Math uses `#[@label]` to embed the native markup reference in an equation.
LyX's page-only/number-only formatting is discarded. When adjacent text
would extend the label name, an empty `/**/` comment terminates the reference
without adding visible space. Invalid names remain comments with warnings.
Numbering and reference styling belong in your Typst setup, including heading,
equation and page numbering where those elements are referenced.

## PythonTeX module and nested custom environments

The custom `PythonTeX.module` declarations are supported directly. PythonTeX
Flex names and standalone raw LaTeX ERT commands match case-insensitively and
emit the module's canonical names: for example, `Flex pyv`, `Flex PYV` and raw
`\pyv{weight}` all produce a `#PyV()[...]` wrapper. Unrelated custom environment
names retain their original case. Complete raw block environments such as
`\begin{pycode}[session]...\end{pycode}` use the same literal conversion and
preserve an explicit optional session. Mixed or incomplete raw LaTeX stays in
the ordinary commented fallback.

| Module construct | Imported representation |
| --- | --- |
| `PyCode`, `PyBlock`, `PyVerbatim`, `PySub`, `PyConsole` | Named wrapper containing a native fenced Python raw block |
| `Py`, `PyC`, `PyB`, `PyV`, `PyS` | Named wrapper containing native inline Python raw content |
| Optional Session argument | Positional content argument on that wrapper |
| `PrintPythonTeX` layout | `#PrintPythonTeX()[body]` output-request wrapper |

For example, a `PyCode` inset with a session imports as:

````typst
#PyCode([session-name])[
```python
for value in values:
    print(value)
```
]
````

Python indentation, spaces, blank lines, explicit native newlines, backslashes,
and punctuation are preserved without Typst escaping. Physical source wrapping
within a LyX paragraph is joined; paragraph breaks become code newlines. Fences
are lengthened when code contains backticks. Inline expressions use single
backticks on each side, retaining empty bodies and boundary whitespace. If an
inline expression contains backticks, it uses a longer inline fence when
possible. Multiline inline text containing backticks, or inline text ending in
a backtick, uses native `raw(..., block: false)` to preserve it exactly.
`PySub`/`PyS` templates remain literal. No Python executes during import, no
computed output is reconstructed, and no custom function definitions are added.
Define the wrappers in your Typst project to choose their behavior.

Unfamiliar content-bearing insets and layouts become nested named Typst
wrappers instead of comments containing their entire native source. Each wrapper
retains its own arguments; arguments of a nested custom layout are not copied to
its parent. Nested text, math, figures and references use their ordinary import
paths, including when embedded within PythonTeX wrappers. Code around embedded
insets remains raw. Unmapped inset properties stay in a compact comment; ordinary
native display/default settings are discarded. Unsupported leaf insets without
structured content continue to retain their source in comments.

## Editable table source

Each native table uses the first row as its header and emits this structure,
with as many columns as the source requires:

```typst
#let widths = (1fr,auto,auto,auto,auto)
#let alignment = (left,center,center,center,center)
#let header = table.header([Parameter],[Symbol],[Units],[Value],[±])
#let contents = (
	[Rod length], [$L$], [$m$], [3.0], [0.01],
	[Rod diameter], [$D$], [$m m$], [10.0], [0.001],
)
#table(columns:widths,align:alignment,header,..contents)
```

The first column is flexible and left aligned; subsequent columns size to their
contents and center their contents. Change the declarations after importing to
adjust the table. Text emphasis and translated math remain in content blocks.
Each body row occupies one source line when its cells are single-line content;
paragraphs, nested tables and deferred material use multiline blocks as needed.

Multiple tables repeat the same declaration names in source order. Nested
content blocks keep their own local declarations. Existing figure/table captions
remain outside the table data. Single-column tables use one-element tuples with
a trailing comma. A header-only table has an empty `contents` tuple. Empty cells
remain empty blocks. Missing cells are padded; extra cells widen the imported
grid so contents are never truncated. Dimension normalization produces a warning.
The source's first row is used even when LyX's long-table header flags differ.

## Read-only command-line inspection

The independent structural inspector still runs without the GUI or conversion:

```sh
python TyX-0.57.2.pyz --inspect-lyx document.lyx
python TyX-0.57.2.pyz --inspect-lyx document.lyx --json
python TyX-0.57.2.pyz --inspect-lyx document.lyx --json --tree
```

From extracted source, replace `python TyX-0.57.2.pyz` with `python -m tyx`.
Inspection uses only Python's standard library and does not start the GUI.

## What is retained

The parser records the document envelope, header properties, modules, preamble,
local layouts, paragraph layouts, deeper nesting, insets and hybrid table markup.
Paragraph layouts can have arbitrary names. Repeated and unknown header
properties retain their order and literal values. Preambles, local definitions
and formula payloads remain uninterpreted. Text lines are retained separately;
the parser does not infer spaces or paragraph breaks from physical line endings.

Unknown directives, inset types and balanced blocks retain their original source.
Missing and mismatched closing markers produce diagnostics and an inspectable
partial tree. The original binary input is retained even when decoding fails.
No referenced files are loaded, and no TeX, external commands or conversions run.
The source file is never modified.

## Reports and exit status

The default report lists metadata, layouts, insets and findings with source lines.
`--tree` adds structural nodes. JSON reports also contain table summaries,
unknown constructs and diagnostics with stable codes and severity levels.
With both `--json` and `--tree`, the report includes the exact decoded source and
a flat node list. Each node has an ID, parent ID, depth, character bounds and line
bounds. Offsets refer to decompressed Python text, not UTF-8 byte positions.
The flat representation avoids recursive JSON limits on deeply nested documents.

| Status | Meaning |
| --- | --- |
| `0` | Inspection completed with no structural or decoding errors; warnings may exist |
| `1` | Malformed input, decoding error, unreadable file, invalid gzip or size limit |
| `2` | Invalid command-line arguments |

The JSON `valid` field means no parser errors were found. It does not establish
semantic compatibility with LyX or a successful future import.

## Versions, encodings and limits

The document format counter is distinct from the LyX application version and the
format used by layout definitions. Counters 544, 620 and 643 are recognized;
other counters receive an `unverified-format` warning and are still inspected.
The parser does not upgrade or downgrade files or validate layout semantics.

Plain and gzip-compressed UTF-8 files are accepted, preserving BOMs, line endings
and whitespace. Invalid UTF-8 is retained through surrogate escapes and reported
as an error. Legacy encodings are not guessed or converted. JSON escapes these
characters so malformed input still produces a readable report.

Both input and decompressed content are limited to 64 MiB by default. The Python
API accepts a positive `max_bytes` override; the CLI uses the default.

## Python API

```python
from tyx.core.lyx import parse_lyx
from tyx.services.lyx import read_lyx

document = read_lyx("document.lyx")
same_document = parse_lyx(document.original_bytes)
for node in document.root.walk():
    if node.kind == "inset":
        print(node.name, node.line, document.raw(node))
```

The result and its records are immutable. `original_bytes` retains the input
container; `text` retains the decompressed source. `raw(node)` returns its exact
source slice. `metadata.values(name)` returns every value of a direct header
property. `diagnostics` distinguishes errors, warnings and informational notes.
For basic conversion, use `from tyx.core.lyx import import_lyx`, then
`result = import_lyx(document)`. `result.text` is the converted Typst source and
`result.diagnostics` contains parser and conversion findings. The file service
`tyx.services.lyx.import_lyx_file(path)` combines reading and conversion. These
APIs do not write files; the GUI opens the result as an unsaved Typst document.

Return to [workspace and tools](index.md).
