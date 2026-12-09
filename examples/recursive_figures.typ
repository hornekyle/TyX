#set text(size: 11pt)
#set math.equation(numbering: "(1)")
#let mass = 2

= Recursive figure editing

Click the folded figure to edit its caption, body, and label.

#figure(
  caption: [Force follows $ F = #mass a $. The inset is @fig-inset.],
)[
  #rect(width: 6cm, height: 1cm, fill: rgb("c9e8ed"))

  #figure(caption: [An inset with $x^2 + y^2$.])[
    #circle(radius: 8mm, fill: rgb("e8d6ad"))
  ] <fig-inset>
] <fig-force>

See @fig-force for the complete figure, and @fig-inset for the inset.

The figure body remains commands. Only equations inside its editor get images.
