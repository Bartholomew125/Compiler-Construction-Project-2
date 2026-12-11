import odenc.langs.lang_cond.compiler as compiler_cond
from odenc.langs.lang_cond_cmov.pretty import PrettyPrinter
from odenc.interpreter import UnexpectedAstNode
from odenc.ast import (
    Program,
    Stmt,
    AssignStmt,
    IfStmt,
    Expr,
    IfThenElseExpr,
    CMovIfThenElseExpr,
    Body,
    Block,
    Constant,
    VarValue,
    PrintStmt,
    CompareOp,
)
from odenc.x86_ast import (
    X86Program,
    X86Instr,
    Instr,
    Variable,
    Immediate,
    X86Arg,
)


class Compiler(compiler_cond.Compiler):
    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()

    def compile_program(self, prog: Program) -> X86Program:
        prog_after_shrink = self.remap_ops_program(prog)
        prog_after_rco = self.rco_program(prog_after_shrink)
        prog_with_marked_ternary = self.mark_cmov_ternary_program(prog_after_rco)

        prog_after_explicate = self.explicate_program(prog_with_marked_ternary)
        prog_after_isel = self.isel_cprogram(prog_after_explicate)

        prog_after_ra = self.ra_program(prog_after_isel)
        prog_after_patch = self.patch_program(prog_after_ra)

        return prog_after_patch

    def mark_cmov_ternary_program(self, prog: Program) -> Program:
        return Program(self.mark_cmov_ternary_body(prog.body))

    def mark_cmov_ternary_body(self, body: Body) -> Body:
        # This compiler stage does not produce any new var_decs or func_decs
        return Body(
            body.var_decls,
            body.fun_decls,
            self.mark_cmov_ternary_block(body.block)
        )

    def mark_cmov_ternary_block(self, block: Block) -> Block:
        new_stmts = []

        for stmt in block.stmts:
            new_stmts.append(self.mark_cmov_ternary_stmt(stmt))

        return Block(new_stmts)

    def mark_cmov_ternary_stmt(self, stmt: Stmt) -> Stmt:
        match stmt:
            case PrintStmt(expr):
                new_expr = self.mark_cmov_ternary_expr(expr)
                return PrintStmt(new_expr)

            case AssignStmt(name, value):
                new_value = self.mark_cmov_ternary_expr(value)
                return AssignStmt(name, new_value)

            case IfStmt(condition, true, false):
                new_condition = self.mark_cmov_ternary_expr(condition)
                new_true = self.mark_cmov_ternary_block(true)
                new_false = self.mark_cmov_ternary_block(false)
                return IfStmt(new_condition, new_true, new_false)

            case _:
                raise UnexpectedAstNode(stmt)
            
    def mark_cmov_ternary_expr(self, expr: Expr) -> Expr:
        match expr:
            case IfThenElseExpr(condition, true, false):
                if (
                    isinstance(condition, CompareOp)
                    and isinstance(true, (Constant, VarValue))
                    and isinstance(false, (Constant, VarValue))
                ):
                    return CMovIfThenElseExpr(condition, true, false)

        # No other expr is turned into a conditional move
        return expr

    def isel_stmt(self, stmt: Stmt) -> list[compiler_cond.X86Instr]:
        match stmt:
            case AssignStmt(dest_name, expr) if isinstance(expr, CMovIfThenElseExpr):
                dest = Variable(dest_name)

                left_cmp_arg = self.isel_atomic_expr_to_arg(expr.condition.left)
                right_cmp_arg = self.isel_atomic_expr_to_arg(expr.condition.right)
                cmov = f"cmov{self.isel_compare_cond_suffix(expr.condition)}"

                false_arg = self.isel_atomic_expr_to_arg(expr.false)

                # The true arg will be moved using cmov
                # Since it doesnt support immediates we must handle those
                true_arg = self.isel_atomic_expr_to_arg(expr.true)
                help_instr, true_arg = self.isel_arg_to_location(true_arg)

                return [
                    Instr("movq", [false_arg, dest]),
                    *help_instr,
                    Instr("cmpq", [right_cmp_arg, left_cmp_arg]),
                    Instr(cmov, [true_arg, dest])
                ]

        return super().isel_stmt(stmt)

    def isel_arg_to_location(self, arg: X86Arg) -> tuple[list[X86Instr], X86Arg]:
        if isinstance(arg, Immediate):
            new_arg = Variable(self.get_unique_name())
            return (
                [Instr("movq", [arg, new_arg])], new_arg
            )

        return [], arg