from collections.abc import Iterable

from networkx import DiGraph

import odenc.langs.lang_cond.compiler as compiler_cond
from odenc.ast import Program
from odenc.interpreter import UnexpectedAstNode
from odenc.x86_ast import AsmLabel, Comment, Jump, X86Block, X86Program


class Compiler(compiler_cond.Compiler):
    def compile_program(self, prog: Program) -> X86Program:
        prog = super().compile_program(prog)
        return self.fallthrough_opt_program(prog)

    def fallthrough_opt_program(self, prog: X86Program) -> X86Program:
        cfg_tail_only = self.compute_control_flow_graph(prog, "main", tail_only=True)

        joined_labels: list[list[str]] = [["main"]]

        for prev, next, is_tail in self.tails_first_traversal(cfg_tail_only, "main"):
            if next is None:
                continue

            if is_tail:
                joined = False
                for joins in joined_labels:
                    if joins[-1] == prev:
                        joins.append(next)
                        joined = True
                        continue
                if not joined:
                    joined_labels.append([next])

        for joins in joined_labels:
            if len(joins) < 2:
                continue

            front = prog.bodies.pop(joins[0])
            for label in joins[1:]:
                tail = prog.bodies.pop(label)
                front = self.fto_replace_tail_jump_block(front, label, tail)
            prog.bodies[joins[0]] = front

        return prog

    def tails_first_traversal(
        self, graph: DiGraph, start: str
    ) -> Iterable[tuple[str, str | None, bool]]:
        no_tails: list[str] = []
        children: dict[str, dict[str, bool]] = graph.adj[start]

        if len(children) == 0:
            yield start, None, False

        for label, data in children.items():
            if data.get("tail") == True:
                yield start, label, True
                yield from self.tails_first_traversal(graph, label)
            else:
                no_tails.append(label)

        for label in no_tails:
            yield from self.tails_first_traversal(graph, label)

    def fto_replace_tail_jump_block(
        self, front: X86Block, tail_label: str, tail: X86Block, include_tail_label=False
    ) -> X86Block:
        match front.instrs[-1]:
            case Jump(label):
                assert label == tail_label
            case _:
                raise UnexpectedAstNode(front.instrs[-1])

        instrs = front.instrs[:-1]
        instrs.append(Comment(f"Inlined {tail_label}"))
        if include_tail_label:
            instrs.append(AsmLabel(tail_label))
        instrs += tail.instrs[:]

        return X86Block(instrs)
