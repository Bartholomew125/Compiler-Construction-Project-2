from typing import List, Tuple

from odenc import Program
from odenc.ast import (
    Body,
    Block,
    Stmt,
    AssignStmt,
    PrintStmt,
    Expr,
    Constant,
    BinaryOp,
    FuncCall,
    VarValue,
    AddOp,
    ArithmeticOp,
    SubOp,
    MulOp,
    DivOp,
    ModOp,
)
from odenc.interpreter import UnexpectedAstNode
from odenc.langs.lang_var.pretty import PrettyPrinter
from odenc.x86_ast import (
    X86Program,
    X86Function,
    DeclVar,
    X86Block,
    Variable,
    Immediate,
    X86Arg,
    Instr,
    Reg,
    X86Instr,
    Callq,
    Deref,
    Comment,
)


class Compiler:
    def __init__(self):
        self.unique_number = 0

    def get_unique_name(self, name: str = "__tmp") -> str:
        self.unique_number += 1
        return f"{name}_{self.unique_number}"

    def compile_program(self, prog: Program) -> X86Program:
        # TODO: SemCheck missing!
        prog_after_rco = self.rco_program(prog)
        prog_after_isel = self.isel_program(prog_after_rco)
        prog_after_asl = self.asl_program(prog_after_isel)
        prof_after_patch = self.patch_program(prog_after_asl)
        return prof_after_patch

    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()

    ########################################################################
    # RCO: REMOVE COMPLEX OPERANDS
    def rco_program(self, prog: Program) -> Program:
        body = self.rco_body(prog.body)
        return Program(body)

    def rco_body(self, body: Body) -> Body:
        new_vars, new_block = self.rco_block(body.block)
        return Body(
            var_decls=body.var_decls + new_vars,
            fun_decls={},
            block=new_block,
        )

    def rco_block(self, block: Block) -> Tuple[List[str], Block]:
        new_vars = []
        new_stmts = []

        for stmt in block.stmts:
            vs, ss = self.rco_stmt(stmt)
            new_vars.extend(vs)
            new_stmts.extend(ss)

        return new_vars, Block(new_stmts)

    def rco_stmt(self, stmt: Stmt) -> Tuple[List[str], List[Stmt]]:
        match stmt:
            case PrintStmt(expr):
                new_vars, new_stmts, new_expr = self.rco_expr(expr, True)
                new_stmts.append(PrintStmt(new_expr))
                return new_vars, new_stmts

            case AssignStmt(name, expr):
                new_vars, new_stmts, new_expr = self.rco_expr(expr, False)
                new_stmts.append(AssignStmt(name, new_expr))
                return new_vars, new_stmts

            case _:
                raise UnexpectedAstNode

    def rco_expr(
        self, expr: Expr, need_atomic: bool
    ) -> Tuple[List[str], List[Stmt], Expr]:
        match expr:
            case VarValue(_):
                return [], [], expr

            case Constant(value):
                if need_atomic and not self.fits_into_32bit(value):
                    new_var = self.get_unique_name()
                    new_stmt = AssignStmt(new_var, Constant(value))
                    return [new_var], [new_stmt], VarValue(new_var)

                else:
                    return [], [], expr

            case BinaryOp(left, right):
                left_vars, left_stms, left_expr = self.rco_expr(left, True)
                right_vars, right_stms, right_expr = self.rco_expr(right, True)

                new_vars = left_vars + right_vars
                new_stmts = left_stms + right_stms

                new_expr = expr.with_new_arguments(left=left_expr, right=right_expr)

                if need_atomic:
                    tmp_var = self.get_unique_name()

                    new_vars.append(tmp_var)
                    new_stmts.append(AssignStmt(tmp_var, new_expr))

                    return new_vars, new_stmts, VarValue(tmp_var)

                else:
                    return new_vars, new_stmts, new_expr

            case FuncCall("input", []):
                if not need_atomic:
                    return [], [], expr

                new_var = self.get_unique_name()
                new_stmt = AssignStmt(new_var, expr)

                return [new_var], [new_stmt], VarValue(new_var)

            case _:
                raise UnexpectedAstNode(expr)

    @staticmethod
    def fits_into_32bit(value: int) -> bool:
        return -(2**31) <= value < (2**31)

    ########################################################################
    # ISEL: Instruction selection
    def isel_program(self, prog: Program) -> X86Program:
        main_body = self.isel_body(prog.body)
        return X86Program({"main": main_body})

    def isel_body(self, body: Body) -> X86Function:
        # we only support 64bit integers, so every variable needs exactly 8b of memory
        var_decls = [DeclVar(var_name, 8) for var_name in body.var_decls]

        block = self.isel_block(body.block)

        # stack_frame_size is computed later
        return X86Function(block, var_decls, stack_frame_size=0)

    def isel_block(self, block: Block) -> X86Block:
        instrs = []
        pretty = self.pretty_printer()
        for stmt in block.stmts:
            instrs.append(Comment(pretty.pretty(stmt)))
            instrs += self.isel_stmt(stmt)

        return X86Block(instrs)

    def isel_stmt(self, stmt: Stmt) -> list[X86Instr]:
        match stmt:
            case PrintStmt(expr):
                arg = self.isel_atomic_expr_to_arg(expr)
                return [
                    Instr("movq", [arg, Reg("rdi")]),
                    Callq("__odenc_runtime_print", 1),
                ]

            case AssignStmt(dest_name, Constant(value)):
                return [Instr("movq", [Immediate(value), Variable(dest_name)])]

            case AssignStmt(dest_name, VarValue(src_name)):
                if src_name == dest_name:
                    return []

                return [Instr("movq", [Variable(src_name), Variable(dest_name)])]

            case AssignStmt(dest_name, FuncCall("input", [])):
                return [
                    Callq("__odenc_runtime_input", 0),
                    Instr("movq", [Reg("rax"), Variable(dest_name)]),
                ]

            case AssignStmt(dest_name, arith_op) if isinstance(arith_op, ArithmeticOp):
                dest = Variable(dest_name)
                left_arg = self.isel_atomic_expr_to_arg(arith_op.left)
                right_arg = self.isel_atomic_expr_to_arg(arith_op.right)

                match arith_op:
                    case AddOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("addq", [right_arg, dest]),
                        ]

                    case SubOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("subq", [right_arg, dest]),
                        ]

                    case MulOp(_, _):
                        return [
                            Instr("movq", [left_arg, dest]),
                            Instr("imulq", [right_arg, dest]),
                        ]

                    case DivOp(_, _):
                        return [
                            Instr("movq", [left_arg, Reg("rax")]),
                            Instr("cqto", []),
                            Instr("idivq", [right_arg]),
                            Instr("movq", [Reg("rax"), dest]),
                        ]

                    case ModOp(_, _):
                        return [
                            Instr("movq", [left_arg, Reg("rax")]),
                            Instr("cqto", []),
                            Instr("idivq", [right_arg]),
                            Instr("movq", [Reg("rdx"), dest]),
                        ]

                    case _:
                        raise UnexpectedAstNode()

            case _:
                raise UnexpectedAstNode()

    @staticmethod
    def isel_atomic_expr_to_arg(expr: Expr) -> X86Arg:
        match expr:
            case VarValue(var_name):
                return Variable(var_name)

            case Constant(value):
                return Immediate(value)

            case _:
                raise UnexpectedAstNode()  # only handle atomic expressions

    ########################################################################
    # ASL: ASSIGN LOCATIONS
    def asl_program(self, prog: X86Program) -> X86Program:
        main = prog.bodies["main"]
        assert isinstance(main, X86Function)

        main_body = self.asl_body(main)
        return X86Program({"main": main_body})

    def asl_body(self, body: X86Function) -> X86Function:
        locations = {}
        offset = 8

        var_decls = []
        zero_init = []
        for decl in body.var_decls:
            location = Deref("rbp", -offset)
            locations[decl.name] = location
            offset += decl.size
            var_decls.append(DeclVar(decl.name, decl.size, locations[decl.name]))

            assert decl.size == 8
            zero_init.append(Instr("movq", [Immediate(0), location]))

        # align to 16 byte
        offset = ((offset + 15) // 16) * 16

        block_without_vars = self.resolve_vars_block(body.block, locations)

        block_zero_initialized = X86Block(
            [
                Comment("Initialize variables:"),
                *zero_init,
                Comment("Function body:"),
                *block_without_vars.instrs,
            ]
        )

        # stack_frame_size is computed later
        return X86Function(block_zero_initialized, var_decls, stack_frame_size=offset)

    def resolve_vars_block(
        self, block: X86Block, locations: dict[str, X86Arg]
    ) -> X86Block:
        assert all(not isinstance(x, Variable) for x in locations.values())
        instrs = [self.resolve_vars_instr(instr, locations) for instr in block.instrs]
        return X86Block(instrs)

    def resolve_vars_instr(
        self, instr: X86Instr, locations: dict[str, X86Arg]
    ) -> X86Instr:
        match instr:
            case Instr(instr, args):
                new_args = [self.resolve_vars_arg(arg, locations) for arg in args]
                return Instr(instr, new_args)

            case Callq(_, _):
                return instr

            case Comment(_):
                return instr

            case _:
                raise UnexpectedAstNode()

    def resolve_vars_arg(self, arg: X86Arg, locations: dict[str, X86Arg]) -> X86Arg:
        match arg:
            case Variable(var_name):
                return locations[var_name]

            case _:
                return arg

    ########################################################################
    # PATCH: Fix to respect quirks of x86
    def patch_program(self, prog: X86Program) -> X86Program:
        main = prog.bodies["main"]
        assert isinstance(main, X86Function)

        body = self.patch_function(main)
        return X86Program({"main": body})

    def patch_function(self, func: X86Function) -> X86Function:
        assert isinstance(func.stack_frame_size, int)
        prelude = [
            Comment("Function prelude"),
            Instr("pushq", [Reg("rbp")]),
            Instr("movq", [Reg("rsp"), Reg("rbp")]),
            Instr("subq", [Immediate(func.stack_frame_size), Reg("rsp")]),
        ]

        block = self.patch_block(func.block)

        concl = [
            Comment("Function conclusion"),
            Instr("addq", [Immediate(func.stack_frame_size), Reg("rsp")]),
            Instr("popq", [Reg("rbp")]),
            Instr("retq", []),
        ]

        block = X86Block(prelude + block.instrs + concl)
        return X86Function(block, func.var_decls, func.stack_frame_size)

    def patch_block(self, block: X86Block) -> X86Block:
        instrs = []
        for instr in block.instrs:
            instrs += self.patch_instr(instr)

        return X86Block(instrs)

    def patch_instr(self, instr: X86Instr) -> list[X86Instr]:
        match instr:
            # x86 support IMM64 is the target argument is a register
            case Instr("movq", [Immediate(v), t]) if not self.fits_into_32bit(
                v
            ) and isinstance(t, Deref):
                return [
                    Instr("movq", [Immediate(v), Reg("rax")]),
                    Instr("movq", [Reg("rax"), t]),
                ]

            # imulq may only have a memory access on the first operand
            case Instr("imulq", [s, t]) if isinstance(t, Deref):
                return [
                    Instr("movq", [t, Reg("rax")]),
                    Instr("imulq", [s, Reg("rax")]),
                    Instr("movq", [Reg("rax"), t]),
                ]

            # division support no mnemonics
            case Instr("idivq", [Immediate(c)]):
                return [
                    Instr("movq", [Immediate(c), Reg("rcx")]),
                    Instr("idivq", [Reg("rcx")]),
                ]

            # x86 support only supports one argument with memory access
            case Instr(mnemonic, [s, t]) if isinstance(s, Deref) and isinstance(
                t, Deref
            ):
                return [
                    Instr("movq", [s, Reg("rax")]),
                    Instr(mnemonic, [Reg("rax"), t]),
                ]

            case _:
                return [instr]
