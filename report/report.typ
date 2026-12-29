#set page(
  header: [_Andreas Kapp Lindquist_ #h(1fr) *Project 2* #h(1fr) _Navid Samanghoon_],
  number-align: center,
  numbering: "<1>"
)

#let rainbow(content) = {
  set text(fill: gradient.linear(..color.map.rainbow))
  box(content)
}

#set par(
  justify: true,
  justification-limits: (
    spacing: (min: 100%, max: 300%)
  )
)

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
comparison. This is an important characteristic, since the ternary operator
only evaluates the selected expression. A conditional move should therefore only
be implemented if neither expression has side effects or modifies existing
variables.

A simple demonstrative example is "`cond ? y : input()`". The ternary operator
only requires a user input if the condition is false, but upon replacing it with
a conditional move, we would force a user input regardless of the condition,
effectively changing the programs behavior.

On the other hand it would be quite beneficial to replace 
"`1 < 2 ? 7 : x + y + 5`".
Although the false expression ends up as a _BlockExpr_ after rco, since we
would need temporary variables, it is a safe block with no side effects. Both
expressions can therefore be evaluated before the comparison, without
introducing any behavioral change. One minor detail is that 7 is a constant.
Since the instruction doesn't allow immediates, we must move it to a register,
but that is an easy fix. This ternary operation can be writing like so in pseudo
assembly:
```
movq !x, %rcx
addq !y, %rcx
addq $5, %rcx

movq $7, %rbx

cmpq $2, $1
cmovlq %rcx, %rbx
```
The result then lives in `%rbx`.

== b)
We implemented tests for all combinations of
1. Ternary operation returns True or False
2. Using Constants, Complex Operations, and `input()` as either conditions, true
   value and false value.
An example using a return value of True, and `input()` as the False value is
```
// TEST {"in": [2], "expected_out": [1]}
var x;
x = (1 < 2) ? 1 : input();
print(x);
```

== c)
`mark_cmov_ternary_program` is implemented following the exact same structure as
other compiler phases. It traverses the AST starting from `Program`, `Body`,
`Block`, `Stmt`, and finally `Expr`, to systematically find `IfThenElseExpr`
nodes. Nothing interesting really happens at the higher levels, as the
implementation mainly reconstructs the program by recursively going through the
children.

At the statement level we only handle `AssignStmt` nodes since this is a simplified
implementation. The real transformation happens at expression level, where
selected `IfThenElseExpr` nodes are replaced with `CmovIfThenElseExpr` nodes.
For an `IfThenElseExpr` to be marked in our simplified implementation, it must
fulfill the following requirements:
1. The condition must be a `CompareOp`
2. The true expression must either be a variable or a constant
3. The false expression must either be a variable or a constant

If all three are met, a `CmovIfThenElseExpr` node is returned, updating the
inner expression of the parent node, otherwise the expression is not changed.

== d)
At instruction selection we must now handle `AssignStmt` nodes containing
a `CmovIfThenElseExpr` and convert them into a list of X86 instructions.

The implementation is straight forward. First we create a destination variable,
using the left hand side of the assignment. Next the two comparison arguments
are extracted, and the appropriate comparison suffix is determined. 

As previously discussed, the false expression is assigned as the default value
to the destination using a simple `movq`. Meaning no special handling is needed
for the false expression. But since a `cmov` is used on the true expression,
constants turned into immediates are problematic. We first considered resolving
this issue using a helper during instruction selection, however since
instruction selection does not support introducing new variables in contrast to
rco, we decided to take care of it later in the patch-phase. We therefore,
during the patch phase, identify `cmov` instructions where the source is an
immediate, move the immediate to `%RAX`, and apply the `cmov` from `%RAX` to its
destination.

In short our implementation follows the below steps:
1. Moves false expression as default value to destination
2. Sets up the comparison and `cmov` instruction
3. Fixes illegal instructions during patch-phase

= Mandatory Task 2: Block layout and fall-through optimization

== a)
The algorithm we propose uses the compilers existing infrastructure from earlier
stages to first compute a control flow graph (CFG). After which we now have
collection of nodes, where edges indicate possible jumps to other nodes. We
therefore suggest starting from the `main` block in the CFG, and applying a
depth first search DFS.

Edges with `tail=False` represent conditional jumps, which must remain unchanged
in the generated assembly code. If such edges are removed, the programs behavior
is changed. On the other hand, edges with `tail=True` represent unconditional
jumps at the end of a block. If the target of the jump is placed immediately
after the current block, it can safely be removed.

While exploring outgoing edges, we therefore prioritize edges with `tail=True`.
We in essence use DFS to create sequences of blocks directly reachable from
their parents, while discovering all nodes.

The discovery obtained from DFS determines the final order of blocks. We now
sequentially iterate the blocks, and inspect their final instructions. If the
instruction is an unconditional jump to the block which immediately follows, it
is simply removed, allowing the block to fall through.

Why does the algorithm not miss the optimization?
Each node in the CFG has a single tail jump. A best case scenario would be to
remove all of these tail jumps, and fall through. However, this is not always
possible. For example two blocks with a tail pointing to the same third block.
In this case we would have to choose either the first or second block to place
before the third. Whatever we choose, we can only remove one jump, while keeping
the other. By removing a tail-jump instruction from block $a$ to block $b$, we
essentially create a new block $a b$, except the label for $b$ still exists. This
allows other blocks to still jump to $b$, but they can never fall through to $b$
anymore, because of $a$'s placement, so by accepting the arrangement of block $a
b$, we gain one point (removed jump instruction), but we also loose the ability
to gain a point from any other potential blocks pointing to $b$. Would we have
chosen any other block $x$ pointing to $b$ in place of $a$, we would simply gain
a point from $x$, but loose a point from $a$.

Our algorithm chooses a permutation of blocks such that any change in the
permutation cannot increase the points (removed jump instructions). That is
because it follows the above principle of always choosing to get the point, and
then only later taking paths that do not get points, just to try and discover
more points. If any other algorithm where to exist that did not do as our does,
it would at some point in the CFG choose to append a block without having a
tail-jump to it. This would lead to a lost point. Example: Given blocks $a$,
$b$, $c$ and $d$, with tail-jumps $a->b, b->c$ and $c->d$, the optimal solution
is $a b c d$. Our algorithm does discover this solution, but if there were a
different solution that chose a non-tail-jump where one was available, say
$a c b d$, we would only loose points. In this case we would loose all three.

== b)
We first found the method `dfs_edges` from the _NetworkX_ library. However, this
method, given a starting node, was only able to choose the next child node based
on the name of this node, without knowing the name of the starting node.

Therefore we opted for creating our own DFS algorithm called
`tail_first_traversal`. It recursively goes to the end of the graph from the
start, and yields edges from the end and up. That is because when merging two
blocks, we pop both from the program, and add one back with the label of the
first block. By going from bottom to top, we keep the labels for the blocks we
pop later.

Our implementation of `fallthrough_opt_program` then uses our DFS algorithm for
generating a list of all the edges in the right order, then it goes through all
of them and merges any nodes with a tail-jump between them. It also checks for
any other edges to the tail block, to determine whether we can remove the tail
blocks label, or we need to keep it because other blocks have jumps to it.

We only support the `X86Block` basic block, and not the `X86Function`. We don't
believe it would be to difficult to add support for, but since there currently
are no functions in the language, it wasn't necessary.

== c)
Using Claude Sonnet 5.6 we have generated 50 programs in our supported language
ranging from 20-100 lines of code. Our experiments are premised on the generated
programs rather than unit tests, to get a more realistic understanding of the
_FTO_ performance. While trying to compile and link our generated programs, we
noticed some of them were failing. This was because they had a constant as the
first argument to a comparison. For example `38 < x` or `38 == x`. This resulted
in an immediate value as the second argument of the `cmpq` instruction. However,
this is not supported for 64-bit immediate values, and thus we needed to patch
it. It turns out a patch was already made for immediates compared with
immediates in _LangCmp_, so we just fixed that patch to support any X86 argument
as the first argument of the comparison. #cite(<cmp>) 

The first experiment quantifies the number of jumps removed by our _FTO_
optimization. The idea is simple. Each generated program is compiled using both
`lang_cond` and `lang_cond_fto`. We then count the number of instructions in the
resulting X86 Programs and compute the difference. From our 50 generated programs
we learned that:
1. The minimum number of jumps removed was 3
2. The maximum number of jumps removed was 53
3. In average we removed 16.4 jumps

From this we can conclude that every single program is affected by our _FTO_.

The second experiment calculates the speedup and consits of two scripts. The
first script `compile_and_link_generated_progs.py` compiles and links the
generated programs again using both `lang_cond` and `lang_cond_fto`. The
resulting executables are stored in two separate directories, `before_fto` and
`after_fto`. Our second script `speed_improvement.sh` executes all 50 programs
from each directory using the same input data. Here we measure the total
execution time for each directory and then calculate the difference. Each single
program was executed 100 times to ensure stable measurements. On CPU we get:

1. Before _FTO_: 6911 ms
2. After _FTO_: 6543 ms
3. Difference: 367 ms.

Giving us an improvement of roughly 5% on our toy examples. We imagine this will
rise significantly with the size and complexity of programs.

#bibliography("refs.bib")
