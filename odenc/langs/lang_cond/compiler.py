from typing import override

import networkx as nx
from networkx import DiGraph

import odenc.langs.lang_cmp.compiler as compiler_cmp
from odenc import Program
from odenc.ast import (
    AssignStmt,
    BinaryOp,
    Block,
    BlockExpr,
    Body,
    CmpNe,
    CompareOp,
    Constant,
    CProgram,
    Expr,
    Fragment,
    FuncCall,
    Goto,
    IfGoto,
    IfStmt,
    IfThenElseExpr,
    LogicalAnd,
    LogicalOr,
    PrintStmt,
    Return,
    Stmt,
    TailStmt,
    VarValue,
)
from odenc.interpreter import UnexpectedAstNode
from odenc.langs.lang_cond.pretty import PrettyPrinter
from odenc.langs.lang_var.register_alloc import color_graph
from odenc.x86_ast import (
    Comment,
    DeclVar,
    Immediate,
    Instr,
    Jump,
    JumpIf,
    Location,
    Reg,
    Variable,
    X86Arg,
    X86Block,
    X86Function,
    X86Instr,
    X86Program,
)


class CProgramBuilder:
    def __init__(self):
        self.fragments: dict[str, Fragment] = {}
        self.var_decls: dict[str, list[DeclVar]] = {}
        self.active_function = "main"
        self.unique_counter = 0

    def add_var_decls(self, name: str, decls: list[DeclVar]):
        self.var_decls[name] = decls

    def build(self) -> CProgram:
        return CProgram(self.fragments, self.var_decls)

    def get_unique_name(self):
        self.unique_counter += 1
        return f".L{self.unique_counter}.{self.active_function}"

    def create_fragment(self, stmts: list[Stmt], label: str | None = None) -> Goto:
        assert len(stmts) > 0
        tail, stmts = (
            stmts[-1],
            stmts[:-1],
        )  # do not use pop to not modify the argument observable by caller

        if len(stmts) == 0 and isinstance(tail, Goto):
            return tail

        assert issubclass(type(tail), TailStmt)
        assert not any(issubclass(type(x), TailStmt) for x in stmts)

        if label is None:
            label = self.get_unique_name()

        self.fragments[label] = Fragment(block=Block(stmts), tail=tail)
        return Goto(label)


class Compiler(compiler_cmp.Compiler):
    def compile_program(self, prog: Program) -> X86Program:
        prog_after_shrink = self.remap_ops_program(prog)
        prog_after_rco = self.rco_program(prog_after_shrink)
        prog_after_explicate = self.explicate_program(prog_after_rco)
        prog_after_isel = self.isel_cprogram(prog_after_explicate)

        prog_after_ra = self.ra_program(prog_after_isel)
        prog_after_patch = self.patch_program(prog_after_ra)

        return prog_after_patch

    def pretty_printer(self) -> PrettyPrinter:
        return PrettyPrinter()

    # Shrink phase
    def remap_ops_program(self, prog: Program) -> Program:
        return Program(self.remap_ops_body(prog.body))

    def remap_ops_body(self, body: Body) -> Body:
        return Body(body.var_decls, body.fun_decls, self.remap_ops_block(body.block))

    def remap_ops_block(self, block: Block) -> Block:
        return Block([self.remap_ops_stmt(s) for s in block.stmts])

    def remap_ops_stmt(self, stmt: Stmt) -> Stmt:
        match stmt:
            case PrintStmt(e):
                return PrintStmt(self.remap_ops_expr(e))

            case AssignStmt(name, e):
                return AssignStmt(name, self.remap_ops_expr(e))

            case IfStmt(cond, true, false):
                true = self.remap_ops_block(true)
                false = self.remap_ops_block(false)

                return IfStmt(self.remap_ops_expr(cond), true, false)

            case _:
                raise UnexpectedAstNode(stmt)

    def remap_ops_expr(self, expr: Expr) -> Expr:
        match expr:
            case LogicalOr(left, right):
                left = self.remap_ops_expr(left)
                right = self.remap_ops_expr(right)
                return IfThenElseExpr(left, Constant(1), right)

            case LogicalAnd(left, right):
                left = self.remap_ops_expr(left)
                right = self.remap_ops_expr(right)
                return IfThenElseExpr(left, right, Constant(0))

            case BinaryOp(left, right):
                left = self.remap_ops_expr(left)
                right = self.remap_ops_expr(right)
                return expr.with_new_arguments(left=left, right=right)

            case Constant(_) | VarValue(_):
                return expr

            case FuncCall(name, args):
                args = [self.remap_ops_expr(a) for a in args]
                return FuncCall(name, args)

            case IfThenElseExpr(cond, true, false):
                return IfThenElseExpr(
                    self.remap_ops_expr(cond),
                    self.remap_ops_expr(true),
                    self.remap_ops_expr(false),
                )

            case _:
                raise UnexpectedAstNode(expr)

    ### RCO
    def rco_stmt(self, stmt: Stmt) -> tuple[list[str], list[Stmt]]:
        match stmt:
            case IfStmt(cond, true, false):
                new_vars, new_stmts, new_cond = self.rco_if_expr(cond)
                true_new_vars, new_true = self.rco_block(true)
                new_vars += true_new_vars

                false_new_vars, new_false = self.rco_block(false)
                new_vars += false_new_vars

                new_stmts.append(IfStmt(new_cond, new_true, new_false))

                return new_vars, new_stmts

            case _:
                return super().rco_stmt(stmt)

    def rco_if_expr(self, expr: Expr) -> tuple[list[str], list[Stmt], Expr]:
        match expr:
            case IfThenElseExpr(cond, true, false):
                cond_vars, cond_stmts, cond_expr = self.rco_if_expr(cond)

                true_vars, true_stmts, true_expr = self.rco_if_expr(true)
                true_expr_with_stmt = (
                    BlockExpr(Block(true_stmts), true_expr) if true_stmts else true_expr
                )

                false_vars, false_stmts, false_expr = self.rco_if_expr(false)
                false_expr_with_stmt = (
                    BlockExpr(Block(false_stmts), false_expr)
                    if false_stmts
                    else false_expr
                )

                new_vars = cond_vars + true_vars + false_vars
                new_expr = IfThenElseExpr(
                    cond_expr, true_expr_with_stmt, false_expr_with_stmt
                )

                return new_vars, cond_stmts, new_expr

            case CompareOp(left, right):
                left_vars, left_stmts, left_expr = self.rco_expr(left, True)
                right_vars, right_stmts, right_expr = self.rco_expr(right, True)
                return (
                    left_vars + right_vars,
                    left_stmts + right_stmts,
                    expr.with_new_arguments(left=left_expr, right=right_expr),
                )

        return self.rco_expr(expr, True)

    def rco_expr(
        self, expr: Expr, need_atomic: bool
    ) -> tuple[list[str], list[Stmt], Expr]:
        match expr:
            case IfThenElseExpr(_, _, _):
                new_vars, cond_stmts, new_expr = self.rco_if_expr(expr)

                if need_atomic:
                    new_tmp_var = self.get_unique_name()
                    new_tmp_assign = AssignStmt(new_tmp_var, new_expr)
                    return (
                        new_vars + [new_tmp_var],
                        cond_stmts + [new_tmp_assign],
                        VarValue(new_tmp_var),
                    )

                return new_vars, cond_stmts, new_expr

            case LogicalOr(_, _) | LogicalAnd(_, _):
                # we expect RCO to run after the remap_ops phase
                raise UnexpectedAstNode(expr)

            case _:
                return super().rco_expr(expr, need_atomic)

    def explicate_program(self, prog: Program) -> CProgram:
        builder = CProgramBuilder()

        cont = [Return(Constant(0))]
        new_frag = self.explicate_block(prog.body.block, cont, builder)

        builder.create_fragment(new_frag, "main")
        builder.add_var_decls("main", [DeclVar(n, 8) for n in prog.body.var_decls])

        return builder.build()

    def explicate_block(
        self, block: Block, cont: list[Stmt], builder: CProgramBuilder
    ) -> list[Stmt]:
        for stmt in reversed(block.stmts):
            cont = self.explicate_stmt(stmt, cont, builder)
        return cont

    def explicate_stmt(
        self, stmt: Stmt, cont: list[Stmt], builder: CProgramBuilder
    ) -> list[Stmt]:
        match stmt:
            case AssignStmt(name, expr):
                return self.explicate_assign(name, expr, cont, builder)

            case PrintStmt(_):
                return [stmt] + cont

            case IfStmt(compare, true, false):
                goto_after_if = builder.create_fragment(cont)
                true_branch = self.explicate_block(true, [goto_after_if], builder)
                false_branch = self.explicate_block(false, [goto_after_if], builder)
                return self.explicate_pred(compare, true_branch, false_branch, builder)

            case _:
                raise UnexpectedAstNode(stmt)

    def explicate_assign(
        self, name: str, expr: Expr, cont: list[Stmt], builder: CProgramBuilder
    ) -> list[Stmt]:
        match expr:
            case BlockExpr(block, expr):
                new_stmts = self.explicate_assign(name, expr, cont, builder)
                return self.explicate_block(block, new_stmts, builder)

            case IfThenElseExpr(cond, true, false):
                after_if = [builder.create_fragment(cont)]

                assign_if_true = self.explicate_assign(name, true, after_if, builder)
                assign_if_false = self.explicate_assign(name, false, after_if, builder)

                return self.explicate_pred(
                    cond, assign_if_true, assign_if_false, builder
                )

            case _:
                return [AssignStmt(name, expr)] + cont

    def explicate_pred(
        self, cond: Expr, true: list[Stmt], false: list[Stmt], builder: CProgramBuilder
    ) -> list[Stmt]:
        assert len(true) > 0
        assert len(false) > 0

        match cond:
            case VarValue(name):
                goto_true = builder.create_fragment(true)
                goto_false = builder.create_fragment(false)
                return [
                    IfGoto(CmpNe(VarValue(name), Constant(0)), goto_true, goto_false)
                ]

            case CompareOp(_, _):
                goto_true = builder.create_fragment(true)
                goto_false = builder.create_fragment(false)
                return [IfGoto(cond, goto_true, goto_false)]

            case Constant(v):
                return true if v != 0 else false

            case BlockExpr(block, expr):
                new_stmts = self.explicate_pred(expr, true, false, builder)
                return self.explicate_block(block, new_stmts, builder)

            case IfThenElseExpr(inner_cond, inner_true, inner_false):
                goto_outer_true = builder.create_fragment(true)
                goto_outer_false = builder.create_fragment(false)

                new_inner_true = self.explicate_pred(
                    inner_true, [goto_outer_true], [goto_outer_false], builder
                )
                new_inner_false = self.explicate_pred(
                    inner_false, [goto_outer_true], [goto_outer_false], builder
                )

                return self.explicate_pred(
                    inner_cond, new_inner_true, new_inner_false, builder
                )

            case _:
                raise UnexpectedAstNode(cond)

    # isel
    def isel_cprogram(self, cprog: CProgram) -> X86Program:
        blocks_or_functions = {".Lconcl.main": X86Block([])}
        for label, fragment in cprog.frags.items():
            block = self.isel_fragment(label.split(".")[-1], fragment)

            if label == "main":
                blocks_or_functions[label] = X86Function(
                    block, cprog.var_decls["main"], 0
                )
            else:
                blocks_or_functions[label] = block

        return X86Program(blocks_or_functions)

    def isel_fragment(self, label: str, fragment: Fragment) -> X86Block:
        block_instrs = self.isel_block(fragment.block).instrs
        tail_instrs = self.isel_tail_stmt(label, fragment.tail)
        return X86Block(block_instrs + tail_instrs)

    def isel_tail_stmt(self, label: str, tail: TailStmt) -> list[X86Instr]:
        comment = Comment(self.pretty_printer().pretty(tail))

        match tail:
            case Return(e):
                retval = self.isel_atomic_expr_to_arg(e)
                return [
                    comment,
                    Instr("movq", [retval, Reg("rax")]),
                    Jump(f".Lconcl.{label}"),
                ]

            case Goto(l):
                return [comment, Jump(l)]

            case IfGoto(CompareOp(left, right), Goto(true_label), Goto(false_label)):
                left_arg = self.isel_atomic_expr_to_arg(left)
                right_arg = self.isel_atomic_expr_to_arg(right)

                return [
                    comment,
                    Instr("cmpq", [right_arg, left_arg]),
                    JumpIf(self.isel_compare_cond_suffix(tail.compare), true_label),
                    Jump(false_label),
                ]

            case _:
                raise UnexpectedAstNode(tail)

    def compute_control_flow_graph(
        self, prog: X86Program, start: str, tail_only=False
    ) -> DiGraph[str]:
        graph: DiGraph[str] = DiGraph()

        unexplored: list[str] = [start]
        seen_nodes: set[str] = {
            start,
        }

        while unexplored:
            active = unexplored.pop()
            block = prog.get_block(active)
            instrs = block.get_instructions()

            for i, stmt in enumerate(instrs):
                is_last_instr = i + 1 == len(instrs)
                target = None
                match stmt:
                    case Jump(label):
                        target = label

                    case JumpIf(_, label):
                        target = label

                    case _:
                        continue

                assert target is not None
                if target not in seen_nodes:
                    seen_nodes.add(target)
                    unexplored.append(target)

                if not tail_only or is_last_instr:
                    graph.add_edge(active, target, tail=is_last_instr)

        return graph

    def la_function(
        self, prog: X86Program, cfg: DiGraph
    ) -> tuple[dict[str, set[Location]], dict[X86Instr, set[Location]]]:
        live_before_block: dict[str, set[Location]] = {}
        live_after_instr: dict[X86Instr, set[Location]] = {}

        for block_name in nx.topological_sort(nx.reverse(cfg)):
            block = prog.get_block(block_name)

            after = set()
            for pred in cfg.adj[block_name]:
                after |= live_before_block[pred]

            before, after = self.la_block(block, after)
            live_before_block[block_name] = before
            live_after_instr |= after

        return live_before_block, live_after_instr

    def la_instr_reads_from(self, instr: X86Instr) -> set[Location]:
        match instr:
            case Jump(_):
                return set()
            case JumpIf(_, _):
                return set()
            case _:
                return super().la_instr_reads_from(instr)

    def la_instr_writes_to(self, instr: X86Instr) -> set[Location]:
        match instr:
            case Jump(_):
                return set()
            case JumpIf(_, _):
                return set()
            case _:
                return super().la_instr_writes_to(instr)

    def resolve_vars_instr(
        self, instr: X86Instr, locations: dict[str, X86Arg]
    ) -> X86Instr:
        match instr:
            case Jump(_):
                return instr
            case JumpIf(_, _):
                return instr
            case _:
                return super().resolve_vars_instr(instr, locations)

    def ra_program(self, p: X86Program) -> X86Program:
        return X86Program(self.ra_function(p, "main"))

    def ra_function(
        self, prog: X86Program, func_name: str
    ) -> dict[str, X86Function | X86Block]:
        func = prog.bodies[func_name]
        assert isinstance(func, X86Function)

        cfg = self.compute_control_flow_graph(prog, func_name)
        assert nx.is_directed_acyclic_graph(cfg)

        _live_before_block, live_after = self.la_function(prog, cfg)
        # assert len(live_before_block[func_name]) == 0, ("Todo: we currently do not support uninitialized variables", live_before_block[func_name])

        interference_graph = self.la_interference_graph(live_after)

        variables = {Variable(x.name) for x in func.var_decls}

        (color, spills) = color_graph(interference_graph, variables)

        callee_saved_regs = sorted(
            self.ra_used_callee_saved_registers(variables, color)
        )
        push_callee_saved = [Instr("pushq", [Reg(r)]) for r in callee_saved_regs]
        pop_callee_saved = [Instr("pop", [Reg(r)]) for r in reversed(callee_saved_regs)]

        num_callee = len(callee_saved_regs)
        locations: dict[str, Location] = {
            x.id: self.ra_identify_home(color[x], 8 + 8 * num_callee) for x in variables
        }

        stack_space = self.align(8 * (num_callee + len(spills)), 16) - 8 * num_callee

        resolved_blocks = {}
        for block_name in cfg.nodes:
            block_with_vars = self.resolve_vars_block(
                prog.get_block(block_name), locations
            )
            resolved_blocks[block_name] = block_with_vars

        concl_name = f".Lconcl.{func_name}"
        resolved_blocks[concl_name] = X86Block(
            [
                *resolved_blocks[concl_name].instrs,
                Comment("Restore callee-saved variables:"),
                *pop_callee_saved,
                Comment("Function conclusion"),
                Instr("addq", [Immediate(stack_space), Reg("rsp")]),
                Instr("popq", [Reg("rbp")]),
                Instr("retq", []),
            ]
        )

        prelude = X86Block(
            [
                Comment("Function prelude"),
                Instr("pushq", [Reg("rbp")]),
                Instr("movq", [Reg("rsp"), Reg("rbp")]),
                Instr("subq", [Immediate(stack_space), Reg("rsp")]),
                Comment("Save callee-saved variables:"),
                *push_callee_saved,
                Comment("Function body:"),
                *resolved_blocks[func_name].instrs,
            ]
        )
        decls = [DeclVar(d.name, d.size, locations[d.name]) for d in func.var_decls]
        resolved_blocks[func_name] = X86Function(prelude, decls, stack_space)

        return resolved_blocks

    def patch_program(self, prog: X86Program) -> X86Program:
        bodies = {}

        for name, func_or_block in prog.bodies.items():
            if isinstance(func_or_block, X86Function):
                bodies[name] = self.patch_block(func_or_block.block)
            else:
                bodies[name] = self.patch_block(func_or_block)

        return X86Program(bodies)

    @override
    def patch_instr(self, instr: X86Instr) -> list[X86Instr]:
        match instr:
            # cmpq does not support immediates of more than 32-bit as the second
            # argument. Thus we need to move it to a register first.
            # argument. https://www.felixcloutier.com/x86/cmp
            case Instr("cmpq", [Location(), Immediate(v)]):
                return [
                    Instr("movq", [Immediate(v), Reg("rax")]),
                    Instr("cmpq", [instr.args[0], Reg("rax")]),
                ]

        return super().patch_instr(instr)
