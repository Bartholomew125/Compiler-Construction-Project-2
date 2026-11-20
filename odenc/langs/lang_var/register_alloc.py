from typing import List, Set

import networkx as nx

from odenc.x86_ast import Location, Reg

CALLCONV_CALLER_SAVED: Set[str] = {
    "rax",
    "rcx",
    "rdx",
    "rsi",
    "rdi",
    "r8",
    "r9",
    "r10",
    "r11",
}
CALLCONV_CALLEE_SAVED: Set[str] = {"rsp", "rbp", "rbx", "r12", "r13", "r14", "r15"}

RESERVED_REGISTERS: Set[str] = {"rax", "r11", "r15", "rsp", "rbp", "__flag"}
GENERAL_REGISTERS: List[str] = [
    "rcx",
    "rdx",
    "rsi",
    "rdi",
    "r8",
    "r9",
    "r10",
    "rbx",
    "r12",
    "r13",
    "r14",
]

REGISTERS_FOR_RA: List[str] = GENERAL_REGISTERS
CALLCONV_ARG_REGISTERS: List[str] = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"]

CALLCONV_CALLER_SAVED_FOR_RA = CALLCONV_CALLER_SAVED.difference(
    RESERVED_REGISTERS
).intersection(set(REGISTERS_FOR_RA))
CALLCONV_CALLEE_SAVE_FOR_ALLOC = CALLCONV_CALLEE_SAVED.difference(
    RESERVED_REGISTERS
).intersection(set(REGISTERS_FOR_RA))

BYTE_TO_FULL_REG = {
    "ah": "rax",
    "al": "rax",
    "bh": "rbx",
    "bl": "rbx",
    "ch": "rcx",
    "cl": "rcx",
    "dh": "rdx",
    "dl": "rdx",
}

REGISTER_COLORS = {"rax": -1, "rsp": -2, "rbp": -3, "r11": -4, "r15": -5, "__flag": -6}

for i, r in enumerate(REGISTERS_FOR_RA):
    REGISTER_COLORS[r] = i

extra_arg_registers = list(set(CALLCONV_ARG_REGISTERS) - set(REGISTERS_FOR_RA))
for i, r in enumerate(extra_arg_registers):
    REGISTER_COLORS[r] = -i - 6


def color_graph(
    graph: nx.Graph, variables: set[Location]
) -> tuple[dict[Location, int], set[Location]]:
    def chose_first_available(unavailable):
        i = 0
        while i in unavailable:
            i += 1
        return i

    spills = set()
    unavail_colors = {}

    for var in variables:
        if not graph.has_node(var):
            graph.add_node(var)

    queue = []
    color = {}
    for r in REGISTERS_FOR_RA:
        color[Reg(r)] = REGISTER_COLORS[r]

    for x in variables:
        adj_reg = [y for y in graph.adj[x] if isinstance(y, Reg)]
        unavail_colors[x] = set().union([REGISTER_COLORS[r.id] for r in adj_reg])
        queue.append(x)

    while queue:  # n iterations
        # this is horrible; replace with PQ:
        queue.sort(key=lambda u: len(unavail_colors[u]))
        v = queue.pop()
        c = chose_first_available(unavail_colors[v])
        color[v] = c
        if c >= len(REGISTERS_FOR_RA):
            spills.add(v)

        for u in graph.adj[v]:  # n iterations
            if not isinstance(u, Reg):
                unavail_colors[u].add(c)

    return color, spills
