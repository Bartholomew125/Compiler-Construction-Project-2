import odenc.langs.lang_ops.compiler as compiler_ops
from odenc.ast import (
    AssignStmt,
    CmpEq,
    CmpGe,
    CmpGt,
    CmpLe,
    CmpLs,
    CmpNe,
    CompareOp,
    Stmt,
)
from odenc.interpreter import UnexpectedAstNode
from odenc.langs.lang_cmp.pretty import PrettyPrinter
from odenc.x86_ast import (
    ByteReg,
    Immediate,
    Instr,
    Location,
    Reg,
    Variable,
    X86Arg,
    X86Instr,
)


class Compiler(compiler_ops.Compiler):
    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()

    def isel_stmt(self, stmt: Stmt) -> list[X86Instr]:
        match stmt:
            case AssignStmt(dest_name, arith_op) if isinstance(arith_op, CompareOp):
                dest = Variable(dest_name)
                left_arg = self.isel_atomic_expr_to_arg(arith_op.left)
                right_arg = self.isel_atomic_expr_to_arg(arith_op.right)
                set_instr = f"set{self.isel_compare_cond_suffix(arith_op)}"

                return [
                    Instr(
                        "cmpq", [right_arg, left_arg]
                    ),  # AT&T syntax swaps the arguments
                    Instr(set_instr, [ByteReg("rcx")]),
                    Instr("movzbq", [ByteReg("rcx"), dest]),
                ]

        return super().isel_stmt(stmt)

    def isel_compare_cond_suffix(self, compare: CompareOp) -> str:
        match compare:
            case CmpEq(_, _):
                return "e"
            case CmpNe(_, _):
                return "ne"
            case CmpLs(_, _):
                return "l"
            case CmpGt(_, _):
                return "g"
            case CmpLe(_, _):
                return "le"
            case CmpGe(_, _):
                return "ge"
            case _:
                raise UnexpectedAstNode(compare)

    def la_instr_reads_from(self, instr: X86Instr) -> set[Location]:
        match instr:
            case Instr("movzbq", [s, _]):
                return self.la_argument_to_location(s)
            case Instr(setCC, _) if setCC.startswith("set"):
                return set()
            case _:
                return super().la_instr_reads_from(instr)

    def la_instr_writes_to(self, instr: X86Instr) -> set[Location]:
        match instr:
            case Instr("movzbq", [_, t]):
                return self.la_argument_to_location(t)
            case Instr(setCC, [t]) if setCC.startswith("set"):
                return self.la_argument_to_location(t)
            case Instr("cmpq", _):
                return set()
            case _:
                return super().la_instr_writes_to(instr)

    def patch_instr(self, instr: X86Instr) -> list[X86Instr]:
        match instr:
            # cmpq does not support immediates of more than 32-bit as the second
            # argument. Thus we need to move it to a register first.
            # argument. https://www.felixcloutier.com/x86/cmp
            case Instr("cmpq", [X86Arg(), Immediate(v)]):
                return [
                    Instr("movq", [Immediate(v), Reg("rax")]),
                    Instr("cmpq", [instr.args[0], Reg("rax")]),
                ]

            case _:
                return super().patch_instr(instr)
