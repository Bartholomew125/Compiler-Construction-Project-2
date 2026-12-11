from abc import ABC, abstractmethod
from importlib import import_module
from pathlib import Path
from typing import Any

import odenc
from odenc import Program
from odenc.driver import assemble_and_link
from odenc.x86_ast import X86Program


class Language(ABC):
    @abstractmethod
    def name(self):
        pass

    def import_module(self, submodule: str | Any = None):
        path = f"odenc.langs.lang_{self.name()}"
        if submodule is not None:
            path += f".{submodule}"

        return import_module(path)

    def pretty(self, prog: Program) -> str:
        prettifier = self.import_module("pretty").PrettyPrinter()
        return prettifier.pretty(prog)

    def parse(self, code: str) -> Program:
        return odenc.parse(code, lang=self)

    def interpret(self, prog: str | Program, *args, **kwargs):
        if isinstance(prog, str):
            prog = self.parse(prog)

        return odenc.interpret(prog, lang=self, *args, **kwargs)

    def compiler(self):
        mod = self.import_module("compiler")
        return mod.Compiler()

    def compile(self, prog: str | Program) -> X86Program:
        if isinstance(prog, str):
            prog = self.parse(prog)

        return self.compiler().compile_program(prog)

    def compile_and_link(self, prog: str | Program | X86Program, output_path: Path):
        x86 = self.compile(prog) if not isinstance(prog, X86Program) else prog
        assemble_and_link(x86, output_path)


class LangInt(Language):
    def name(self):
        return "int"


class LangVar(Language):
    def name(self):
        return "var"


class LangOps(Language):
    def name(self):
        return "ops"


class LangCmp(Language):
    def name(self):
        return "cmp"


class LangCond(Language):
    def name(self):
        return "cond"


class LangCondFTO(Language):
    def name(self):
        return "cond_fto"


class LangCondCMov(Language):
    def name(self):
        return "cond_cmov"
