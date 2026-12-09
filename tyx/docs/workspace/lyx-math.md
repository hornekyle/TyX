# LyX math translation

Import a `.lyx` file through **File → Import LyX…** or **Open…**. Native formulas
now become editable Typst equations. Reimport the original LyX file to translate
math that an earlier TyX version left commented in an imported `.typ` file.
The LyX original remains untouched.

## Unicode and native structures

| LaTeX | Typst |
| --- | --- |
| `\alpha + \beta = \gamma` | `$α + β = γ$` |
| `\sum_{i=1}^{n} x_i` | `$∑_(i = 1)^n x_i$` |
| `\int_a^b f(x)\,dx` | `$∫_a^b f\(x\) #h(0.16667em) d x$` |
| `\alpha\cdot\beta\times\gamma` | `$α ⋅ β × γ$` |
| `\frac{a+b}{c_d}` | `$frac(a + b, c_d)$` |
| `\sqrt[3]{x}` | `$root(3, x)$` |
| `\mathbb{R}` | `$ℝ$` |

The translator uses the bundled Unicode symbol table. It inserts spaces between
independent variables so LaTeX `abc` becomes Typst `a b c`, rather than an
undefined variable named `abc`. Decimal numbers and grouped scripts stay intact.
Structural functions remain functions when a symbol cannot express their
meaning: fractions, roots, accents and matrix construction are examples.

Supported structures include:

- Inline `$…$` and `\(…\)`; display `$$…$$`, `\[…\]` and equation environments.
- Grouped and single-token scripts, primes, limits and limit/script overrides.
- Fractions, display/text fractions, binomials, continued fractions, generalized
  fractions with standard or absent rules, and legacy infix fractions.
- Square and indexed roots; fixed and scalable paired or one-sided delimiters.
- Standard Greek letters, operators, relations, arrows, integrals, sums and sets.
- Standard named operators, custom `\operatorname`, math classes and negation.
- Matrix variants, small matrices, basic arrays, augmented matrix rules and cases.
- Equation, align, alignat, flalign, eqnarray, gather, multline, split, aligned and
  gathered environments, including starred forms where applicable.
- Accents, over/under bars and braces, annotated arrows and stacked annotations.
- Mathematical font variants, Unicode blackboard/script/bold letters where
  available, ordinary and mixed math/text, and bold/italic text fragments.
- Spacing commands, phantom boxes, boxed expressions, cancellation and basic
  named or hexadecimal text colors.

## Macros and numbering

Explicit `\newcommand`, `\renewcommand`, `\providecommand`, `\def`, `\gdef` and
`\DeclareMathOperator` definitions can supply up to nine arguments, including a
default first optional argument. Definitions in body FormulaMacro insets are
applied in source order. The LyX preamble is ignored, including its definitions. Macro expansion is token based: nested
groups remain groups and argument boundaries are preserved. Ordinary brace and
environment scopes are respected, and recursive/excessive expansion stops with
a diagnostic. Original FormulaMacro declarations remain comments for reference;
their uses become expanded native math.

Equation labels become Typst labels. Equations use plain native inline/display
math; import does not generate per-equation `#math.equation(...)` wrappers.
Local tags (`\tag`, including starred tags), numbering suppression/overrides,
counter changes, display-spacing controls, style declarations and LyX lock
markers are discarded. Their formatting arguments are skipped without trying
to translate commands inside those arguments.

Alignments without labels remain one native aligned equation. An alignment with
row labels becomes separate display equations so each label still identifies
its own content. Scripts, mathematical font notation, delimiters and alignment
points remain. Explicit fraction variants retain their mathematical structure.

For equation references, set your document-wide numbering rule as needed, e.g.
`#set math.equation(numbering: "(1)")`. Import does not insert a local numbering
rule for each equation.

References use Typst's native reference formatting.

## Diagnostics and limits

This is a structural math translator, not a TeX interpreter. It does not load
LaTeX packages, execute TeX programming or read referenced files. Conditional
preamble definitions, package-specific commands without a supported mapping,
delimited TeX macro parameters, custom math environments and arbitrary TeX
programming require review. A supported macro may express a package command's
meaning without requiring the package itself.

If any part of an equation is unsupported or malformed, **the entire original
equation remains a comment** and a warning identifies its source line. TyX never
replaces it with a silently incomplete live formula. Other equations continue
to translate. Macro changes in a failed formula do not affect subsequent math.

Typst chooses its native fonts and spacing. Explicit row gaps, outer array rules,
mixed per-column array alignment, inline alignment positioning and non-centered
continued-fraction numerators can differ; layout notes identify these cases.
Separately labeled alignment rows preserve label ownership rather than cross-row alignment.
More complex rule thicknesses and nested alignment labels are left for review.

Limits bound source size, token count, nesting, macro expansion and output size.
Exceeding one preserves the original formula and reports `math-limit`.
Untranslated LaTeX outside math, such as title/author metadata, retains the
earlier comment behavior. Custom document environments remain calls without
generated definitions.

## Python API

```python
from tyx.core.lyx.math_translation import collect_macros, translate_math

definitions, errors = collect_macros(r"\newcommand{\R}{\mathbb{R}}")
context = {definition.name: definition for definition in definitions}
result = translate_math(r"$x\in\R$", macros=context)
if result.complete:
    print(result.code)  # $x ∈ ℝ$
else:
    print(result.diagnostics)
```

`MathTranslation` always has `code`, `body`, `display`, `diagnostics` and `macros`.
On failure, `code` and `body` are empty. Diagnostic lines are relative to the
supplied expression; the LyX importer maps them back to native source lines.
Inputs and previously supplied macro mappings are not modified. The API is
independent of Tk and Typst's compiler; the normal preview service handles the
generated native code.

See the official [Typst math reference](https://typst.app/docs/reference/math/)
and [LaTeX migration guide](https://typst.app/docs/guides/for-latex-users/) for
native syntax. Return to [LyX import and inspection](lyx.md).
