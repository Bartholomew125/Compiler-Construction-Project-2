from lark import v_args

import odenc.langs.lang_ops.parser as parser_ops
from odenc.ast import (
    CmpEq,
    CmpGe,
    CmpGt,
    CmpLe,
    CmpLs,
    CmpNe,
)

GRAMMAR = (
    parser_ops.GRAMMAR
    + r"""
%override ?expr_bit_and: expr_bit_and "&" expr_eq          -> expr_bit_and
        | expr_eq

?expr_eq: expr_eq "==" expr_lg                    -> expr_cmp_eq
        | expr_eq "!=" expr_lg                    -> expr_cmp_ne
        | expr_lg

?expr_lg: expr_lg "<"  expr_shift                 -> expr_cmp_ls
        | expr_lg ">"  expr_shift                 -> expr_cmp_gt
        | expr_lg "<=" expr_shift                 -> expr_cmp_le
        | expr_lg ">=" expr_shift                 -> expr_cmp_ge
        | expr_shift
"""
)


@v_args(inline=True)
class Transformer(parser_ops.Transformer):
    def expr_cmp_eq(self, left, right):
        return CmpEq(left, right)

    def expr_cmp_ne(self, left, right):
        return CmpNe(left, right)

    def expr_cmp_ls(self, left, right):
        return CmpLs(left, right)

    def expr_cmp_le(self, left, right):
        return CmpLe(left, right)

    def expr_cmp_gt(self, left, right):
        return CmpGt(left, right)

    def expr_cmp_ge(self, left, right):
        return CmpGe(left, right)
