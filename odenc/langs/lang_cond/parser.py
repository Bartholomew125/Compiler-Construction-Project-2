from lark import v_args

import odenc.langs.lang_cmp.parser as parser_cmp
from odenc.ast import (
    Block,
    IfStmt,
    IfThenElseExpr,
    LogicalAnd,
    LogicalOr,
)

GRAMMAR = (
    parser_cmp.GRAMMAR
    + r"""
%override ?expr: expr_tern

?expr_tern: expr_tern "?" expr ":" expr             -> expr_tern
    | expr_logic_or
    
?expr_logic_or: expr_logic_or "||" expr_logic_and   -> expr_logic_or
    | expr_logic_and
    
?expr_logic_and: expr_logic_and "&&" expr_bit_or    -> expr_logic_and
    | expr_bit_or
    
%extend stmt: "if" expr "{" block "}"               -> stmt_if
    | "if" expr "{" block "}" "else" "{" block "}"  -> stmt_if_else    

"""
)


@v_args(inline=True)
class Transformer(parser_cmp.Transformer):
    def expr_tern(self, cond, true, false):
        return IfThenElseExpr(cond, true, false)

    def expr_logic_or(self, left, right):
        return LogicalOr(left, right)

    def expr_logic_and(self, left, right):
        return LogicalAnd(left, right)

    def stmt_if(self, expr, true):
        return IfStmt(expr, true, Block([]))

    def stmt_if_else(self, expr, true, false):
        return IfStmt(expr, true, false)
