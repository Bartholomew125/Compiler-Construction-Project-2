import odenc.langs.lang_var.interpreter as interpreter_var
from odenc.ast import (
    ArithShiftRightOp,
    BinAndOp,
    BinOrOp,
    BinXorOp,
    Expr,
    ShiftLeftOp,
    ShiftRightOp,
)
from odenc.interpreter import to_int64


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

            case ShiftLeftOp(left, right):
                value_left = self.interp_expr(left, ctx)
                value_right = self.interp_expr(right, ctx)
                # among all operations in this module, left shift is the only one, which may triggern an overflow; so use to_int64
                return to_int64(value_left << (value_right & 0x3F))

            case ShiftRightOp(left, right):
                value_left = self.interp_expr(left, ctx)
                value_right = self.interp_expr(right, ctx)
                return to_int64((value_left % (1 << 64)) >> (value_right & 0x3F))

            case ArithShiftRightOp(left, right):
                value_left = self.interp_expr(left, ctx)
                value_right = self.interp_expr(right, ctx)
                return value_left >> (value_right & 0x3F)

            case _:
                return super().interp_expr(expr, ctx)
