// Add note and warning-box under View → Inline commands.
#let note(title: "", body) = block(stroke: 0.5pt, inset: 8pt)[
  *#title*

  #body
]
#let warning-box(title: "", body) = note(title: title, body)

= Configurable inline commands

#note(title: "A note with nested content")[
  Ordinary Typst markup and an equation $ x^2 + y^2 = z^2 $.

  #warning-box(title: "A nested warning")[
    This body can be edited independently, then applied to its parent draft.
  ]

  #figure(caption: [A caption containing inline mathematics $a+b$.])[
    #rect(width: 30mm, height: 12mm)
  ] <fig-example>
] <note-example>
