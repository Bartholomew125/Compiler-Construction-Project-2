import odenc.langs.lang_cmp.interpreter as interpreter_cmp
from odenc.ast import (
    Expr,
    LogicalOr,
    IfThenElseExpr,
    Stmt,
    IfStmt,
    BlockExpr,
    LogicalAnd,
)
from odenc.interpreter.context import Context


class Interpreter(interpreter_cmp.Interpreter):
    def interp_stmt(self, stmt: Stmt, cont: list[Stmt], ctx):
        match stmt:
            case IfStmt(cond, true, false):
                cond_value = self.interp_expr(cond, ctx)
                if cond_value != 0:
                    self.interp_block(true, ctx)
                else:
                    self.interp_block(false, ctx)

                return self.continue_with_cont(cont, ctx)

            case _:
                return super().interp_stmt(stmt, cont, ctx)

    def interp_expr(self, expr: Expr, ctx: Context):
        match expr:
            case LogicalOr(left, right):
                value_left = self.interp_expr(left, ctx)
                if value_left != 0:
                    return 1

                return self.interp_expr(right, ctx)

            case LogicalAnd(left, right):
                value_left = self.interp_expr(left, ctx)
                if value_left == 0:
                    return 0

                return self.interp_expr(right, ctx)

            case IfThenElseExpr(cond, true, false):
                cond_value = self.interp_expr(cond, ctx)
                return (
                    self.interp_expr(true, ctx)
                    if cond_value != 0
                    else self.interp_expr(false, ctx)
                )

            case BlockExpr(block, expr):
                self.interp_block(block, ctx)
                return self.interp_expr(expr, ctx)

            case _:
                return super().interp_expr(expr, ctx)
