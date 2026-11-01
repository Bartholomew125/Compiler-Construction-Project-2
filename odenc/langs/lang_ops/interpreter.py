import odenc.langs.lang_var.interpreter as interpreter_var
from odenc.ast import (
    BinOrOp,
    BinAndOp,
    BinXorOp,
    Expr,
)


class Interpreter(interpreter_var.Interpreter):
    def interp_expr(self, expr: Expr, ctx):
        match expr:
            case BinOrOp(left, right):
                value_left = self.interp_expr(left, ctx)
                value_right = self.interp_expr(right, ctx)
                return value_left | value_right

            case BinXorOp(left, right):
                value_left = self.interp_expr(left, ctx)
                value_right = self.interp_expr(right, ctx)
                return value_left ^ value_right

            case BinAndOp(left, right):
                value_left = self.interp_expr(left, ctx)
                value_right = self.interp_expr(right, ctx)
                return value_left & value_right

            # TODO: IMPLEMENT SHIFT OPS

            case _:
                return super().interp_expr(expr, ctx)
