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


class ArithmeticOp(BinaryOp): ...


@dataclass(frozen=True, eq=False)
class AddOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class SubOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class MulOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class DivOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class ModOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class BinOrOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class BinXorOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class BinAndOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class ShiftLeftOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class ShiftRightOp(ArithmeticOp): ...


@dataclass(frozen=True, eq=False)
class ArithShiftRightOp(ArithmeticOp): ...
