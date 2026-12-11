from odenc.ast import (
    BinaryOp,
    CmpEq,
    CmpGe,
    CmpGt,
    CmpLe,
    CmpLs,
    CmpNe,
)
from odenc.langs.lang_ops.pretty import PrettyPrinter as PrettyPrinterOps


class PrettyPrinter(PrettyPrinterOps):
    def pretty_binop(self, op: BinaryOp) -> str:
        match op:
            case CmpEq(_, _):
                return "=="
            case CmpNe(_, _):
                return "!="
            case CmpLs(_, _):
                return "<"
            case CmpGt(_, _):
                return ">"
            case CmpLe(_, _):
                return "<="
            case CmpGe(_, _):
                return ">="

            case _:
                return super().pretty_binop(op)
