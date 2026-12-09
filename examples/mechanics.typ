#set text(size: 11pt)
#set math.equation(numbering: "(1)")
#let mass = 2

= Mechanics notes <mechanics>

Click an equation to edit its Typst definition in place.
This inline equation $F = m a$ moves with the paragraph.

The equation of motion is

$ F = #mass dot a $ <eq-motion>

See @eq-motion for the equation of motion and @tab-results for the results.

#figure(
  table(
    columns: 2,
    [Acceleration], [Force],
    [1], [2],
    [2], [4],
  ),
  caption: [Calculated results],
) <tab-results>

// Source text and comments remain ordinary Typst.
// Nested expressions stay visible as source in this first version.
