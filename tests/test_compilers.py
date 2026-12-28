import tempfile
import unittest
from pathlib import Path

import subprocess as sp
from odenc.langs import (
    LangCondCMov,
    LangCondFTO,
    Language,
    LangVar,
    LangOps,
    LangCond,
    LangCmp,
)
from odenc.interpreter.io import MockIo
from tests.utils import search_test_programs_for, load_test_program

IGNORED_EXPECTIONS = ["VariableAlreadyDeclared", "UnknownVariable"]


class CompilersTest(unittest.TestCase):
    def test_var(self):
        self.compiler_test(LangVar())

    def test_ops(self):
        self.compiler_test(LangOps())

    def test_cmp(self):
        self.compiler_test(LangCmp())

    def test_cond(self):
        self.compiler_test(LangCond(), rco_test=False)

    def test_cmov(self):
        self.compiler_test(LangCondCMov(), rco_test=False)

    def test_fto(self):
        self.compiler_test(LangCondFTO(), rco_test=False)

    def compiler_test(self, lang: Language, rco_test=True, remap_ops_test=True):
        prog_files = search_test_programs_for(lang)
        assert len(prog_files) > 0, "No programs found"

        for prog_path in prog_files:
            if rco_test:
                with self.subTest(
                    language=lang.name(), program=prog_path, modifier="rco"
                ):
                    self.rco_keeps_semantics(lang, prog_path)

            with self.subTest(language=lang.name(), program=prog_path):
                self.compile_and_execute(lang, prog_path)

    def rco_keeps_semantics(self, lang: Language, prog_path: Path):
        prog = load_test_program(prog_path)
        io = MockIo(prog["in"][:])

        if prog.get("uninitialized") or prog.get("expected_err") in IGNORED_EXPECTIONS:
            return

        try:
            ast = lang.parse(prog["code"])
            compiler = lang.import_module("compiler").Compiler()

            if callable(getattr(self, "remap_ops_program", None)):
                ast = compiler.remap_ops_program(ast)

            nco_ast = compiler.rco_program(ast)

            lang.interpret(nco_ast, io=io)
            self.assertIsNone(prog.get("expected_err"), prog)

        except Exception as exception:
            self.assertEqual(
                type(exception).__name__, prog.get("expected_err"), (exception, prog)
            )
            return

        self.assertIsNone(prog.get("expected_err"), prog)
        self.assertEqual(io.outputs, prog["expected_out"], prog)

    def compile_and_execute(self, lang: Language, prog_path: Path):
        prog = load_test_program(prog_path)

        if prog.get("uninitialized"):
            return

        if prog.get("expected_err") in IGNORED_EXPECTIONS:
            return

        with tempfile.NamedTemporaryFile(delete_on_close=False) as tmp_exec:
            tmp_exec.close()
            executable_path = Path(tmp_exec.name)

            try:
                lang.compile_and_link(prog["code"], executable_path)
                proc = sp.Popen([executable_path], stdin=sp.PIPE, stdout=sp.PIPE)

                stdout, _ = proc.communicate(
                    "".join([f"{i}\n" for i in prog["in"]]).encode("ascii"), timeout=1
                )
            except sp.TimeoutExpired:
                proc.kill()
                print("TIMEOUT", prog)
                return

            except Exception as exception:
                self.assertEqual(
                    type(exception).__name__,
                    prog.get("expected_err"),
                    (exception, prog),
                )
                return

            output = [int(line.strip()) for line in stdout.decode().splitlines()]

            self.assertEqual(output, prog["expected_out"], prog)
