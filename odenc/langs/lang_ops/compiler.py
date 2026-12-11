import odenc.langs.lang_var.compiler as compiler_var
from odenc.ast import (
    ArithmeticOp,
    ArithShiftRightOp,
    AssignStmt,
    BinAndOp,
    BinOrOp,
    BinXorOp,
    ShiftLeftOp,
    ShiftRightOp,
    Stmt,
)
from odenc.langs.lang_ops.pretty import PrettyPrinter
from odenc.x86_ast import (
    ByteReg,
    Immediate,
    Instr,
    Reg,
    Variable,
    X86Arg,
    X86Instr,
)


class Compiler(compiler_var.Compiler):
    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()

    def isel_stmt(self, stmt: Stmt) -> list[X86Instr]:
        def shift_sequence(instr: str, value: X86Arg, shift_by: X86Arg):
            if isinstance(shift_by, Immediate):
                return [
                    Instr("movq", [value, dest]),
                    Instr(instr, [Immediate(shift_by.value % 64), dest]),
                ]

            return [
                Instr("movq", [shift_by, Reg("rcx")]),
                Instr("movq", [value, dest]),
                Instr(instr, [ByteReg("rcx"), dest]),
            ]

        match stmt:
            case AssignStmt(dest_name, arith_op) if isinstance(arith_op, ArithmeticOp):
                dest = Variable(dest_name)
                left_arg = self.isel_atomic_expr_to_arg(arith_op.left)
                right_arg = self.isel_atomic_expr_to_arg(arith_op.right)

                match arith_op:
                    case BinOrOp(_, _):
                        return [
                            Instr("movq", [left_arg, Reg("rax")]),
                            Instr("orq", [right_arg, Reg("rax")]),
                            Instr("movq", [Reg("rax"), dest]),
                        ]

                    case BinXorOp(_, _):
                        return [
                            Instr("movq", [left_arg, Reg("rax")]),
                            Instr("xorq", [right_arg, Reg("rax")]),
                            Instr("movq", [Reg("rax"), dest]),
                        ]

                    case BinAndOp(_, _):
                        return [
                            Instr("movq", [left_arg, Reg("rax")]),
                            Instr("andq", [right_arg, Reg("rax")]),
                            Instr("movq", [Reg("rax"), dest]),
                        ]

                    case ShiftLeftOp(_, _):
                        return shift_sequence("salq", left_arg, right_arg)

                    case ShiftRightOp(_, _):
                        return shift_sequence("shrq", left_arg, right_arg)

                    case ArithShiftRightOp(_, _):
                        return shift_sequence("sarq", left_arg, right_arg)

        return super().isel_stmt(stmt)
