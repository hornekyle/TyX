// Add callout, numbered, and plain under View → Inline commands.
#let callout(title: none, accent: blue, body) = block(stroke: 0.5pt + accent, inset: 8pt)[
  #if title != none [*#title*]

  #body
]
#let numbered(number, title: "", body) = callout(title: [#number. #title], body)
#let plain(body) = block(inset: 4pt)[#body]

= General arguments and optional parentheses

#callout(
  title: [*Arguments* as content],
  accent: rgb("48658a"),
)[
  This call has multiple named arguments, content, and a function expression.
  Its body contains an equation $ x^2 + y^2 = z^2 $.

  #numbered(2, title: "A nested command")[
    This call combines a positional argument with a named argument.
  ]
] <callout-example>

#plain[
  This command has a body and no parenthesized arguments.
]
