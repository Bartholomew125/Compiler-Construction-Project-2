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
from odenc.x86_ast import X86Instr, Variable, Instr, Deref, Reg, ByteReg, Immediate


class Compiler(compiler_var.Compiler):
    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()

    def isel_stmt(self, stmt: Stmt) -> list[X86Instr]:
        match stmt:
            case AssignStmt(dest_name, arith_op) if isinstance(arith_op, ArithmeticOp):
                dest = Variable(dest_name)
                left_arg = self.isel_atomic_expr_to_arg(arith_op.left)
                right_arg = self.isel_atomic_expr_to_arg(arith_op.right)

                match arith_op:
                    case BinOrOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("orq", [right_arg, dest]),
                        ]

                    case BinXorOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("xorq", [right_arg, dest]),
                        ]

                    case BinAndOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("andq", [right_arg, dest]),
                        ]

                    case ShiftLeftOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("salq", [right_arg, dest]),
                        ]

                    case ShiftRightOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("shrq", [right_arg, dest]),
                        ]

                    case ArithShiftRightOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("sarq", [right_arg, dest]),
                        ]

        return super().isel_stmt(stmt)

    def patch_instr(self, instr: X86Instr) -> list[X86Instr]:
        match instr:
            case Instr(mnemonic, [shift_arg, value_arg]) if mnemonic in [
                "salq",
                "shrq",
                "sarq",
            ]:
                match shift_arg:
                    case ByteReg(_) | Immediate(_):
                        return [instr]

                    case Reg("rcx"):
                        return [Instr(mnemonic, [ByteReg("rcx"), value_arg])]

                    case Deref(_) | Reg(_):
                        return [
                            Instr("movq", [shift_arg, Reg("rcx")]),
                            Instr(mnemonic, [ByteReg("rcx"), value_arg]),
                        ]

                    case _:
                        raise UnexpectedAstNode(shift_arg)

            case _:
                return super().patch_instr(instr)
