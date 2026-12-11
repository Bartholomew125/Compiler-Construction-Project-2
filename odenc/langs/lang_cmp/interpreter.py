from collections.abc import Callable

import odenc.langs.lang_ops.interpreter as interpreter_ops
from odenc.ast import (
    CmpEq,
    CmpGe,
    CmpGt,
    CmpLe,
    CmpLs,
    CmpNe,
    Expr,
)
from odenc.interpreter.context import Context


class Interpreter(interpreter_ops.Interpreter):
    def interp_expr(self, expr: Expr, ctx):
        def compare(
            pred: Callable[[int, int], bool], ctx: Context, left: Expr, right: Expr
        ) -> int:
            value_left = self.interp_expr(left, ctx)
            value_right = self.interp_expr(right, ctx)
            res = pred(value_left, value_right)
            return int(res)

        match expr:
            case CmpEq(left, right):
                return compare(lambda lft, rgt: lft == rgt, ctx, left, right)

            case CmpNe(left, right):
                return compare(lambda lft, rgt: lft != rgt, ctx, left, right)

            case CmpLs(left, right):
                return compare(lambda lft, rgt: lft < rgt, ctx, left, right)

            case CmpGt(left, right):
                return compare(lambda lft, rgt: lft > rgt, ctx, left, right)

            case CmpLe(left, right):
                return compare(lambda lft, rgt: lft <= rgt, ctx, left, right)

            case CmpGe(left, right):
                return compare(lambda lft, rgt: lft >= rgt, ctx, left, right)

            case _:
                return super().interp_expr(expr, ctx)
