from lark import v_args

import odenc.langs.lang_var.parser as parser_var
from odenc.ast import (
    ArithShiftRightOp,
    BinAndOp,
    BinOrOp,
    BinXorOp,
    ShiftLeftOp,
    ShiftRightOp,
)

GRAMMAR = (
    parser_var.GRAMMAR
    + r"""
%override ?expr: expr_bit_or

?expr_bit_or: expr_bit_or "|" expr_bit_xor          -> expr_bit_or
       | expr_bit_xor

?expr_bit_xor: expr_bit_xor "^" expr_bit_and        -> expr_bit_xor
        | expr_bit_and

?expr_bit_and: expr_bit_and "&" expr_shift          -> expr_bit_and
        | expr_shift

?expr_shift: expr_shift "<<" expr_add               -> expr_shift_left
     | expr_shift ">>" expr_add                     -> expr_shift_right
     | expr_shift ">>>" expr_add                    -> expr_arith_shift_right
     | expr_add
"""
)


@v_args(inline=True)
class Transformer(parser_var.Transformer):
    def expr_bit_or(self, left, right):
        return BinOrOp(left, right)

    def expr_bit_xor(self, left, right):
        return BinXorOp(left, right)

    def expr_bit_and(self, left, right):
        return BinAndOp(left, right)

    def expr_shift_left(self, left, right):
        return ShiftLeftOp(left, right)

    def expr_shift_right(self, left, right):
        return ShiftRightOp(left, right)

    def expr_arith_shift_right(self, left, right):
        return ArithShiftRightOp(left, right)
