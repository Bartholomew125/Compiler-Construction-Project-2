from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Self


@dataclass(frozen=True, eq=False)
class AstNode: ...


@dataclass(frozen=True, eq=False)
class Program(AstNode):
    body: Body


@dataclass(frozen=True, eq=False)
class Body(AstNode):
    var_decls: list
    fun_decls: dict
    block: Block


@dataclass(frozen=True, eq=False)
class VarDecls(AstNode):
    names: list[str]


@dataclass(frozen=True, eq=False)
class Stmt(AstNode): ...


@dataclass(frozen=True, eq=False)
class PrintStmt(Stmt):
    expr: Expr


@dataclass(frozen=True, eq=False)
class AssignStmt(Stmt):
    name: str
    value: Expr


@dataclass(frozen=True, eq=False)
class Block(Stmt):
    stmts: list[Stmt]


@dataclass(frozen=True, eq=False)
class Expr(AstNode): ...


@dataclass(frozen=True, eq=False)
class Constant(Expr):
    value: int


@dataclass(frozen=True, eq=False)
class VarValue(Expr):
    name: str


@dataclass(frozen=True, eq=False)
class FuncCall(Expr):
    name: str
    args: list[Expr]


@dataclass(frozen=True, eq=False)
class BinaryOp(Expr):
    left: Expr
    right: Expr

    def with_new_arguments(self, **kwargs) -> Self:
        return replace(self, **kwargs)


### Arith
class ArithmeticOp(BinaryOp): ...


class AddOp(ArithmeticOp): ...


class SubOp(ArithmeticOp): ...


class MulOp(ArithmeticOp): ...


class DivOp(ArithmeticOp): ...


class ModOp(ArithmeticOp): ...


### BitOps


class BinOrOp(ArithmeticOp): ...


class BinXorOp(ArithmeticOp): ...


class BinAndOp(ArithmeticOp): ...


### Shift


class ShiftLeftOp(ArithmeticOp): ...


class ShiftRightOp(ArithmeticOp): ...


class ArithShiftRightOp(ArithmeticOp): ...


### Comparison


class CompareOp(BinaryOp): ...


class CmpEq(CompareOp): ...


class CmpNe(CompareOp): ...


class CmpLs(CompareOp): ...


class CmpLe(CompareOp): ...


class CmpGt(CompareOp): ...


class CmpGe(CompareOp): ...


### Conditional


class LogicalAnd(BinaryOp): ...


class LogicalOr(BinaryOp): ...


@dataclass(frozen=True, eq=False)
class IfStmt(Stmt):
    condition: Expr
    true: Block
    false: Block


@dataclass(frozen=True, eq=False)
class IfThenElseExpr(Expr):
    condition: Expr
    true: Expr
    false: Expr


@dataclass(frozen=True, eq=False)
class CMovIfThenElseExpr(Expr):
    condition: CompareOp
    true: Expr
    false: Expr


@dataclass(frozen=True, eq=False)
class BlockExpr(Expr):
    before: Block
    expr: Expr


@dataclass(frozen=True, eq=False)
class CProgram(AstNode):
    frags: dict[str, Fragment]
    var_decls: dict[str, list]


@dataclass(frozen=True, eq=False)
class Fragment(AstNode):
    block: Block
    tail: TailStmt


class TailStmt(Stmt): ...


@dataclass(frozen=True, eq=False)
class Return(TailStmt):
    expr: Expr


@dataclass(frozen=True, eq=False)
class Goto(TailStmt):
    label: str


@dataclass(frozen=True, eq=False)
class IfGoto(TailStmt):
    compare: CompareOp
    true: Goto
    false: Goto
