import tempfile
import unittest
from pathlib import Path

import subprocess as sp
from odenc.langs import Language, LangVar, LangOps
from odenc.interpreter.io import MockIo
from tests.utils import search_test_programs_for, load_test_program

IGNORED_EXPECTIONS = ["VariableAlreadyDeclared", "UnknownVariable"]


class CompilersTest(unittest.TestCase):
    def test_var(self):
        self.compiler_test(LangVar())

    def test_ops(self):
        self.compiler_test(LangOps())

    def compiler_test(self, lang: Language):
        prog_files = search_test_programs_for(lang)
        assert len(prog_files) > 0, "No programs found"

        for prog_path in prog_files:
            with self.subTest(language=lang.name(), program=prog_path, modifier="rco"):
                self.rco_keeps_semantics(lang, prog_path)

            with self.subTest(language=lang.name(), program=prog_path):
                self.compile_and_execute(lang, prog_path)

    def rco_keeps_semantics(self, lang: Language, prog_path: Path):
        prog = load_test_program(prog_path)
        io = MockIo(prog["in"][:])

        if prog.get("expected_err") in IGNORED_EXPECTIONS:
            return

        try:
            ast = lang.parse(prog["code"])
            compiler = lang.import_module("compiler").Compiler()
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

            except Exception as exception:
                self.assertEqual(
                    type(exception).__name__,
                    prog.get("expected_err"),
                    (exception, prog),
                )
                return

            output = [int(line.strip()) for line in stdout.decode().splitlines()]

            self.assertEqual(output, prog["expected_out"], prog)
