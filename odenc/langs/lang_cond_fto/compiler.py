from collections.abc import Iterable, Iterator

from networkx import DiGraph, dfs_edges, dfs_tree

import odenc.langs.lang_cond.compiler as compiler_cond
from odenc.ast import Program
from odenc.interpreter import UnexpectedAstNode
from odenc.x86_ast import AsmLabel, Comment, Jump, JumpIf, X86Block, X86Program


class Compiler(compiler_cond.Compiler):
    def compile_program(self, prog: Program) -> X86Program:
        prog = super().compile_program(prog)
        return self.fallthrough_opt_program(prog)

    def fallthrough_opt_program(self, prog: X86Program) -> X86Program:
        cfg = self.compute_control_flow_graph(prog, "main")

        edges = list(self.tail_first_traversal(cfg, "main", set()))

        print(edges)

        for u, v, is_tail, is_good in edges:
            if is_tail and is_good:
                front = prog.bodies.pop(u)
                tail  = prog.bodies.pop(v)
                include_tail_label = False
                for u2, v2, _, _ in edges:
                    if u2 == u and v2 == v: continue
                    if v2 == v:
                        include_tail_label = True
                new_block = self.fto_replace_tail_jump_block(front, v, tail, include_tail_label)
                prog.bodies[u] = new_block

        # labels = list(prog.bodies.keys())
        # jump_labels: list[str] = []
        # for block in prog.bodies.values():
        #     jumps: list[Jump | JumpIf] = list(
        #         filter(lambda x: isinstance(x, (Jump, JumpIf)), block.instrs))
        #     jump_labels.extend([j.label for j in jumps])
        #
        # for l in lables:
        #     exists = False
        #     for j in jump_labels:
        #         if j == l: exists = True
            # if not exists:




        return prog
    
    def tail_first_traversal(self, 
         graph: DiGraph[str], start: str, seen: set[str]
    ) ->Iterable[tuple[str, str, bool, bool]]:
        seen.add(start)
        children = self._get_children(graph, start)
        if children is None: return 
        tail, other = children
        if tail not in seen:
            yield from self.tail_first_traversal(graph, tail, seen)
            yield start, tail, True, True
        else:
            yield start, tail, True, False

        for node in other:
            if node not in seen:
                yield from self.tail_first_traversal(graph, node, seen)
            yield start, node, False, True

    def _get_children(self, graph: DiGraph[str], node: str) -> None | tuple[str, list[str]]:
        """
        Return all children of the given node in the graph. The returned value
        is a tuple consisting of first the tail node, and then any other nodes.
        """
        nodes = sorted(
            [(name, False if not data.get("tail") else True)
             for name, data in graph.adj[node].items()],
            key=lambda n: n[1],
            reverse=True
        )
        return ((nodes[0][0], list(map(lambda n: n[0], nodes[1:])))
                if len(nodes) > 0
                else None)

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
