from typing import List, Set

CALLCONV_CALLER_SAFED: Set[str] = {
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

CALLCONV_CALLER_SAVED_FOR_RA = CALLCONV_CALLER_SAFED.difference(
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
