import odenc.langs.lang_var.compiler as compiler_var
from odenc.ast import (
    Stmt,
    AssignStmt,
    BinOrOp,
    BinAndOp,
    ShiftLeftOp,
    ShiftRightOp,
    ArithShiftRightOp,
    BinXorOp,
    ArithmeticOp,
)
from odenc.interpreter import UnexpectedAstNode
from odenc.langs.lang_ops.pretty import PrettyPrinter
from odenc.x86_ast import X86Instr, Variable, Instr, Deref, Reg, ByteReg


class Compiler(compiler_var.Compiler):
    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()


