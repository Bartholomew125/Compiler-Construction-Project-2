from odenc.ast import (
    ArithShiftRightOp,
    BinAndOp,
    BinaryOp,
    BinOrOp,
    BinXorOp,
    ShiftLeftOp,
    ShiftRightOp,
)
from odenc.langs.lang_var.pretty import PrettyPrinter as PrettyPrinterVar


class PrettyPrinter(PrettyPrinterVar):
    def pretty_binop(self, op: BinaryOp) -> str:
        match op:
            case BinOrOp(_, _):
                return "|"
            case BinXorOp(_, _):
                return "^"
            case BinAndOp(_, _):
                return "&"
            case ShiftLeftOp(_, _):
                return "<<"
            case ShiftRightOp(_, _):
                return ">>"
            case ArithShiftRightOp(_, _):
                return ">>>"

            case _:
                return super().pretty_binop(op)
