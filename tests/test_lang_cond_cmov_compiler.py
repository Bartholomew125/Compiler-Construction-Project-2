from odenc.ast import (
    AssignStmt,
    Block,
    Body,
    CMovIfThenElseExpr,
    CmpLs,
    Constant,
    IfThenElseExpr,
    MulOp,
    PrintStmt,
    Program,
)
from odenc.langs.lang_cond_cmov.compiler import Compiler
from tests.utils import MyTestCase

IFTHENELSEEXPR = IfThenElseExpr(
    condition=CmpLs(Constant(1), Constant(2)),
    true=Constant(1),
    false=Constant(2),
)
CMOVIFTHENELSEEXPR = CMovIfThenElseExpr(
    condition=CmpLs(Constant(1), Constant(2)),
    true=Constant(1),
    false=Constant(2),
)

ASSIGN1 = AssignStmt(
    name="var1",
    value=IFTHENELSEEXPR,
)
CMOVASSIGN1 = AssignStmt(
    name="var1",
    value=CMOVIFTHENELSEEXPR,
)

ASSIGN2 = AssignStmt(
    name="var2",
    value=IFTHENELSEEXPR,
)
CMOVASSIGN2 = AssignStmt(
    name="var2",
    value=CMOVIFTHENELSEEXPR,
)

BLOCK = Block([ASSIGN1, ASSIGN2])
CMOVBLOCK = Block([CMOVASSIGN1, CMOVASSIGN2])


class TestMarkCmovTernary(MyTestCase):
    def test_mark_cmov_ternary_expr_mark(self):
        expr = IFTHENELSEEXPR
        expected = CMOVIFTHENELSEEXPR
        actual = Compiler().mark_cmov_ternary_expr(expr)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_expr_no_mark(self):
        expr = MulOp(
            left=Constant(1),
            right=Constant(2),
        )
        expected = expr
        actual = Compiler().mark_cmov_ternary_expr(expr)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_stmt_mark(self):
        stmt = ASSIGN1
        expected = CMOVASSIGN1
        actual = Compiler().mark_cmov_ternary_stmt(stmt)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_stmt_no_mark(self):
        stmt = AssignStmt(name="var1", value=Constant(2))
        expected = stmt
        actual = Compiler().mark_cmov_ternary_stmt(stmt)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_stmt_no_mark_no_assign(self):
        stmt = PrintStmt(expr=Constant(2))
        expected = stmt
        actual = Compiler().mark_cmov_ternary_stmt(stmt)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_block_mark(self):
        block = BLOCK
        expected = CMOVBLOCK
        actual = Compiler().mark_cmov_ternary_block(block)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_block_no_mark(self):
        block = Block(
            [
                PrintStmt(expr=IFTHENELSEEXPR),
                PrintStmt(expr=Constant(1)),
            ]
        )
        expected = Block(
            [
                PrintStmt(expr=IFTHENELSEEXPR),
                PrintStmt(expr=Constant(1)),
            ]
        )
        actual = Compiler().mark_cmov_ternary_block(block)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_body_mark(self):
        body = Body(var_decls=["var1", "var2"], fun_decls={}, block=BLOCK)
        expected = Body(var_decls=["var1", "var2"], fun_decls={}, block=CMOVBLOCK)
        actual = Compiler().mark_cmov_ternary_body(body)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_body_no_mark(self):
        body = Body(
            var_decls=["var1", "var2"],
            fun_decls={},
            block=Block(
                [
                    PrintStmt(Constant(1)),
                    PrintStmt(Constant(2)),
                ]
            ),
        )
        expected = body
        actual = Compiler().mark_cmov_ternary_body(body)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_program_mark(self):
        program = Program(Body(var_decls=["var1", "var2"], fun_decls={}, block=BLOCK))
        expected = Program(
            Body(var_decls=["var1", "var2"], fun_decls={}, block=CMOVBLOCK)
        )
        actual = Compiler().mark_cmov_ternary_program(program)
        self.assertDeepEqual(actual, expected)

    def test_mark_cmov_ternary_program_no_mark(self):
        program = Program(
            Body(
                var_decls=["var1", "var2"],
                fun_decls={},
                block=Block(
                    [
                        PrintStmt(Constant(1)),
                        PrintStmt(Constant(2)),
                    ]
                ),
            )
        )
        expected = program
        actual = Compiler().mark_cmov_ternary_program(program)
        self.assertDeepEqual(actual, expected)
