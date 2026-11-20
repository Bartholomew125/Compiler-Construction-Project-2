from typing import List

from odenc.ast import (
    BinaryOp,
    LogicalOr,
    LogicalAnd,
    IfStmt,
    Stmt,
    IfThenElseExpr,
    Expr,
    BlockExpr,
    CProgram,
    Fragment,
    Goto,
    IfGoto,
    Return,
)
from odenc.langs.lang_int.pretty import Indented, Line
from odenc.langs.lang_cmp.pretty import PrettyPrinter as PrettyPrinterCmp


class PrettyPrinter(PrettyPrinterCmp):
    def pretty(self, x):
        match x:
            case CProgram(_):
                return "\n".join(self.pretty_cprogram(x))

        return super().pretty(x)

    def pretty_cprogram(self, prog: CProgram) -> list[Line]:
        lines = []
        for label in sorted(prog.frags.keys(), reverse=True):
            lines.append(f"{label}:")
            lines.append(self.pretty_fragment(prog.frags[label]))

        return Indented(lines).pretty_lines()

    def pretty_fragment(self, fragment: Fragment) -> Indented:
        lines = []
        for s in fragment.block.stmts:
            lines += self.pretty_stmt(s)
        lines += self.pretty_stmt(fragment.tail)
        return Indented(lines)

    def pretty_binop(self, op: BinaryOp) -> str:
        match op:
            case LogicalOr(_, _):
                return "||"

            case LogicalAnd(_, _):
                return "&&"

            case _:
                return super().pretty_binop(op)

    def pretty_expr(self, expr: Expr, in_complex: bool) -> str:
        match expr:
            case IfThenElseExpr(cond, true, false):
                text = f"{self.pretty_expr(cond, True)} ? {self.pretty_expr(true, True)} : {self.pretty_expr(false, True)}"
                if in_complex:
                    return f"({text})"
                return text

            case BlockExpr(block, expr):
                lines = []
                for stmt in block.stmts:
                    lines += self.pretty_stmt(stmt)
                lines.append(self.pretty_expr(expr, False))

                return "{" + " ".join(Indented(lines).pretty_lines()) + "}"

            case _:
                return super().pretty_expr(expr, in_complex)

    def pretty_stmt(self, stmt: Stmt) -> List[Line | Indented]:
        match stmt:
            case IfStmt(expr, true, false):
                pretty_expr = self.pretty_expr(expr, False)
                true_block = Indented(self.pretty_block(true))

                if len(false.stmts) == 0:
                    return [f"if ({pretty_expr}) {{", true_block, "}"]

                false_block = Indented(self.pretty_block(false))
                return [
                    f"if ({pretty_expr}) {{",
                    true_block,
                    "} else {",
                    false_block,
                    "}",
                ]

            case Goto(label):
                return [f"goto {label};"]

            case IfGoto(cond, Goto(true), Goto(false)):
                return [
                    f"if ({self.pretty_expr(cond, False)}) {{goto {true};}} else {{goto {false};}};"
                ]

            case Return(value):
                return [f"return {self.pretty_expr(value, False)};"]

            case _:
                return super().pretty_stmt(stmt)
