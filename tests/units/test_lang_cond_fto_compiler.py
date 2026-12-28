from odenc.langs.lang_cond_fto.compiler import Compiler
from odenc.x86_ast import (
    AsmLabel,
    Comment,
    Immediate,
    Instr,
    Jump,
    JumpIf,
    X86Block,
    X86Program,
)
from tests.utils import MyTestCase


class TestLangCondFTO(MyTestCase):
    def test_fto_replace_tail_jump_block(self):
        tail_label = "tail"
        front = X86Block([Comment("Hello World"), Jump(tail_label)])
        tail = X86Block(
            [
                Comment("Hello again!"),
            ]
        )
        expected = X86Block(
            [
                Comment("Hello World"),
                Comment(f"Inlined {tail_label}"),
                Comment("Hello again!"),
            ]
        )
        actual = Compiler().fto_replace_tail_jump_block(front, tail_label, tail)
        self.assertDeepEqual(actual, expected)

    def test_fallthrough_opt_program_1(self):
        middle_label = "middle"
        tail_label = "the_tail"
        end_label = "end"
        prog = X86Program(
            {
                "main": X86Block([Comment("Hello World"), Jump(tail_label)]),
                middle_label: X86Block([Comment("Hello?"), Jump(end_label)]),
                tail_label: X86Block([Comment("Hello again!"), Jump(middle_label)]),
                end_label: X86Block([Comment("Bye!")]),
            }
        )
        expected = X86Program(
            {
                "main": X86Block(
                    [
                        Comment("Hello World"),
                        Comment(f"Inlined {tail_label}"),
                        Comment("Hello again!"),
                        Comment(f"Inlined {middle_label}"),
                        Comment("Hello?"),
                        Comment(f"Inlined {end_label}"),
                        Comment("Bye!"),
                    ]
                )
            }
        )
        actual = Compiler().fallthrough_opt_program(prog)
        self.assertDeepEqual(actual, expected)

    def test_fallthrough_opt_program_2(self):
        equal_label = "EQUAL_BLOCK"
        not_equal_label = "NOT_EQUAL_BLOCK"
        end_label = "END_BLOCK"
        prog = X86Program(
            {
                "main": X86Block(
                    [
                        Instr("cmpq", [Immediate(0), Immediate(0)]),
                        JumpIf("eq", equal_label),
                        Jump(not_equal_label),
                    ]
                ),
                not_equal_label: X86Block([Comment("Not Equal"), Jump(end_label)]),
                equal_label: X86Block([Comment("Equal"), Jump(not_equal_label)]),
                end_label: X86Block([Comment("The End")]),
            }
        )
        expected = X86Program(
            {
                "main": X86Block(
                    [
                        Instr("cmpq", [Immediate(0), Immediate(0)]),
                        JumpIf("eq", equal_label),
                        Comment(f"Inlined {not_equal_label}"),
                        AsmLabel(not_equal_label),
                        Comment("Not Equal"),
                        Comment(f"Inlined {end_label}"),
                        Comment("The End"),
                    ]
                ),
                equal_label: X86Block([Comment("Equal"), Jump(not_equal_label)]),
            }
        )
        actual = Compiler().fallthrough_opt_program(prog)
        self.assertDeepEqual(actual, expected)
