# taken (and slightly adapted) from https://github.com/IUCompilerCourse/python-student-support-code/blob/main/x86_ast.py
from __future__ import annotations
from sys import platform
from dataclasses import dataclass


def indent_lines(lines, ws="    "):
    return ws + f"\n{ws}".join([ln.strip() for blk in lines for ln in blk.splitlines()])


def label_name(n: str) -> str:
    return f"_{n}" if platform == "darwin" else n


@dataclass
class X86Program:
    bodies: dict[str, X86Function | X86Block]

    def __str__(self):
        result = ""
        if isinstance(self.bodies, dict):
            for label, body_or_block in self.bodies.items():
                if label == "main":
                    result += "\t.globl " + label_name("main") + "\n"
                result += "\t.align 16\n"
                result += label_name(label) + ":\n"
                result += str(body_or_block)

        result += "\n"
        return result


@dataclass
class X86Function:
    block: X86Block
    var_decls: list[DeclVar]
    stack_frame_size: int | None

    def __str__(self):
        result = indent_lines([str(d) for d in self.var_decls]) + "\n"
        result += str(self.block)
        return result


@dataclass
class X86Block:
    instrs: list[X86Instr]

    def __str__(self):
        return indent_lines([str(s) for s in self.instrs] + ["", ""])


@dataclass(frozen=True)
class X86Instr:
    pass


@dataclass(frozen=True)
class X86Arg:
    pass

    def is_memory_access(self):
        return False


@dataclass(frozen=True)
class Location(X86Arg):
    pass


@dataclass(frozen=True)
class Instr(X86Instr):
    instr: str
    args: list[X86Arg]

    def source(self):
        return self.args[0]

    def target(self):
        return self.args[-1]

    def __str__(self):
        instr = self.instr + " " + ", ".join(str(a) for a in self.args)
        return instr


@dataclass(frozen=True)
class DeclVar(X86Instr):
    name: str
    size: int
    location: None | Deref = None

    def __str__(self):
        if self.location is None:
            return f"/* variable {self.name} with {self.size}b */"
        else:
            return f"/* decl variable {self.name} with {self.size}b located at {self.location} */"


@dataclass(frozen=True)
class Callq(X86Instr):
    func: str
    num_args: int

    def __str__(self):
        return f"callq {label_name(self.func)}"


@dataclass(frozen=True)
class IndirectCallq(Instr):
    func: X86Arg
    num_args: int

    def __str__(self):
        return f"callq *{self.func}"


@dataclass(frozen=True)
class JumpIf(Instr):
    cc: str
    label: str

    def __str__(self):
        return f"j{self.cc} {label_name(self.label)}"


@dataclass(frozen=True)
class Jump(Instr):
    label: str

    def __str__(self):
        return f"jmp {label_name(self.label)}"


@dataclass(frozen=True)
class IndirectJump(Instr):
    target: Location

    def __str__(self):
        return f"jmp *{self.target}"


@dataclass(frozen=True)
class TailJump(Instr):
    func: X86Arg
    arity: int

    def __str__(self):
        return f"tailjmp {self.func}"


@dataclass(frozen=True)
class Variable(Location):
    id: str

    def __str__(self):
        return f"!{self.id}"


@dataclass(frozen=True)
class Immediate(X86Arg):
    value: int

    def __str__(self):
        return f"${self.value}"


@dataclass(frozen=True)
class Reg(Location):
    id: str

    def __str__(self):
        return f"%{self.id}"


def is_register(a: X86Arg) -> bool:
    return isinstance(a, Reg)


@dataclass(frozen=True)
class ByteReg(Reg):
    pass


@dataclass(frozen=True)
class Deref(X86Arg):
    reg: str
    offset: int

    def is_memory_access(self):
        return True

    def __str__(self):
        return f"{self.offset}(%{self.reg})"


@dataclass(frozen=True)
class Global(X86Arg):
    name: str

    def __str__(self):
        return label_name(self.name) + "(%rip)"
