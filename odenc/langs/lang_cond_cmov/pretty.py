import odenc.langs.lang_cond.pretty as pretty_cond
from odenc.ast import Expr, CMovIfThenElseExpr


class PrettyPrinter(pretty_cond.PrettyPrinter):
    def pretty_expr(self, expr: Expr, in_complex: bool) -> str:
        match expr:
            case CMovIfThenElseExpr(cond, true, false):
                text = f"CMOV({self.pretty_expr(cond, True)} ? {self.pretty_expr(true, True)} : {self.pretty_expr(false, True)})"
                if in_complex:
                    return f"({text})"
                return text

            case _:
                return super().pretty_expr(expr, in_complex)
