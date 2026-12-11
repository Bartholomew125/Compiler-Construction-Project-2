#set page(
  header: [_Andreas Kapp Lindquist_ #h(1fr) *Project 1* #h(1fr) _Navid Samanghoon_],
  number-align: center,
  numbering: "<1>"
)

#let rainbow(content) = {
  set text(fill: gradient.linear(..color.map.rainbow))
  box(content)
}

= Mandatory Task 1: Conditional moves

== a)
To implement a ternary operator `expr_con ? expr_true : expr_false` with a
conditional move we must:
1. First evaluate the false expression and move it the destination register
2. Next evaluate the true expression and save the result in a register or memory
   location
3. Lastly evaluate the condition to determine whether the true expression
   overwrites the false expression or not

However this approach forces us to evaluate both expressions, regardless of the
comparisson. This is an important characteristic, since the ternary operator
only evaluates the selected expression. A conditional move should therefore only
be implemented if neither expression has side effects or modifies existing
variables.

A simple demonstrative example is "`cond ? y : input()`". The ternary operator
only requries a user input if the condition is false, but upon replacing it with
a conditional move, we would force a user input regardless of the condition,
effectively changing the programs behavior.

On the other hand it would be quite beneficial to replace "`cond ? 7 : x * y + 5`".
Although the false expression ends up as a _BlockExpr_ after rco, since we
would need temporary variables, it is a safe block with no side effects. Both
expressions can therefore be evaluted before the comparisson, without
introducing any behavioral change. One minor detail is that 7 is a constant.
Since the instruction doesn't allow immediates, we must move it to a register,
but that is an easy fix.
