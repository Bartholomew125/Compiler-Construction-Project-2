# taken (and slightly adapted) from https://github.com/IUCompilerCourse/python-student-support-code/blob/main/x86_ast.py
from __future__ import annotations
from sys import platform
from dataclasses import dataclass

from odenc.interpreter import UnexpectedAstNode


def indent_lines(lines, ws="    "):
    return (
        ws
        + f"\n{ws}".join([ln.strip() for blk in lines for ln in blk.splitlines()])
        + "\n"
    )


def label_name(n: str) -> str:
    return f"_{n}" if platform == "darwin" else n


@dataclass
class X86Program:
    bodies: dict[str, X86Function | X86Block]

    def __str__(self):
        result = ""
        if isinstance(self.bodies, dict):
            for label in sorted(
                self.bodies.keys(),
                key=lambda x: ("." in x, "concl" not in x, x.split(".")[-1] + x),
            ):
                result += "\n"
                if label == "main":
                    result += indent_lines([".globl " + label_name("main")])
                result += indent_lines([".align 16"])
                result += label_name(label) + ":"
                result += str(self.bodies[label])

        result += "\n"
        return result

    def get_block(self, key) -> X86Block:
        """If key points to a block, return the block; if it points to function return the function's block"""
        func_or_block = self.bodies[key]
        match func_or_block:
            case X86Function(block, _, _):
                return block

            case X86Block(_):
                return func_or_block

            case _:
                raise UnexpectedAstNode(key)


@dataclass
class X86Function:
    block: X86Block
    var_decls: list[DeclVar]
    stack_frame_size: int | None

    def __str__(self):
        result = indent_lines([str(d) for d in self.var_decls]) + "\n"
        result += str(self.block)
        return result

    def get_instructions(self):
        return self.block.get_instructions()


@dataclass
class X86Block:
    instrs: list[X86Instr]

    def __str__(self):
        result = ""
        tmp = []

        for instr in self.instrs:
            if isinstance(instr, AsmLabel):
                result += indent_lines(tmp + ["", ""])
                tmp = []
                result += str(instr) + "\n"
            else:
                tmp.append(str(instr))

        result += indent_lines(tmp + ["", ""])
        return result

    def get_instructions(self):
        return [i for i in self.instrs if not isinstance(i, (Comment, AsmLabel))]


# X86Instr is primarily a marker class for all instructions. Note that all subclasses should explicitly
# use `@dataclass(frozen=True, eq=False)`. This ensures that no own __hash__ function is implemented.
# It is crucial that we hash by id, rather than equality as, for instance, the liveness analysis relies on this!
@dataclass(frozen=True, eq=False)
class X86Instr:
    def __hash__(self) -> int:
        return hash(id(self))


@dataclass(frozen=True)
class X86Arg:
    pass

    def is_memory_access(self):
        return False


class Location(X86Arg):
    pass


@dataclass(frozen=True, eq=False)
class AsmLabel(X86Instr):
    label: str

    def __str__(self) -> str:
        return f"{self.label}:"


@dataclass(frozen=True, eq=False)
class Comment(X86Instr):
    text: str = ""

    def __str__(self) -> str:
        return f"\n# {self.text}"


@dataclass(frozen=True, eq=False)
class Instr(X86Instr):
    instr: str
    args: list[X86Arg]

    def __str__(self):
        instr = self.instr + " " + ", ".join(str(a) for a in self.args)
        return instr


@dataclass(frozen=True, eq=False)
class DeclVar(X86Instr):
    name: str
    size: int
    location: None | Location = None

    def __str__(self):
        if self.location is None:
            return f"# variable {self.name} with {self.size}b"
        else:
            return f"# decl variable {self.name} with {self.size}b located at {self.location}"


@dataclass(frozen=True, eq=False)
class Callq(X86Instr):
    func: str
    num_args: int

    def __str__(self):
        return f"callq {label_name(self.func)}"


@dataclass(frozen=True, eq=False)
class IndirectCallq(Instr):
    func: X86Arg
    num_args: int

    def __str__(self):
        return f"callq *{self.func}"


@dataclass(frozen=True, eq=False)
class JumpIf(X86Instr):
    cc: str
    label: str

    def __str__(self):
        return f"j{self.cc} {label_name(self.label)}"


@dataclass(frozen=True, eq=False)
class Jump(X86Instr):
    label: str

    def __str__(self):
        return f"jmp {label_name(self.label)}"


@dataclass(frozen=True, eq=False)
class IndirectJump(X86Instr):
    target: Location

    def __str__(self):
        return f"jmp *{self.target}"


@dataclass(frozen=True, eq=False)
class TailJump(X86Instr):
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
    id: str

    def __str__(self):
        names = {
            "rax": "al",
            "rbx": "bl",
            "rcx": "cl",
            "rdx": "dl",
            "rsi": "sil",
            "rdi": "dil",
            "rbp": "bpl",
            "rsp": "spl",
            "r8": "r8b",
            "r9": "r9b",
            "r10": "r10b",
            "r11": "r11b",
            "r12": "r12b",
            "r13": "r13b",
            "r14": "r14b",
            "r15": "r15b",
        }
        return f"%{names[self.id]}"


@dataclass(frozen=True)
class Deref(Location):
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
