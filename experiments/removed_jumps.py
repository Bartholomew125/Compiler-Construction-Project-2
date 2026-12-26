"""
The goal of this experiment is to quantify the number of jumps which are removed
by the implemented FTO.

We therefore measure:

    instrs_before_FTO - instrs_after_FTO
"""

from pathlib import Path
import json

from odenc.langs import LangCond, LangCondFTO


root = Path(__file__).parent.parent 
progs_path = root / "progs" / "generated_progs" / "programs.jsonl"

progs = []

with progs_path.open(mode="r", encoding="utf-8") as f:
    for line in f:
        prog = json.loads(line)["program"]

        progs.append(prog)

lang_cond = LangCond()
lang_cond_fto = LangCondFTO()

jmps_removed = []

for prog in progs:
    instrs_before = 0
    instrs_after = 0

    prog_before = lang_cond.compile(prog)
    for body in prog_before.bodies.values():
        instrs_before += len(body.get_instructions())

    prog_after = lang_cond_fto.compile(prog)
    for body in prog_after.bodies.values():
        instrs_after += len(body.get_instructions())

    # The only instructions that should disappear are the jumps
    jmps_removed.append(instrs_before - instrs_after)

print("Here are some statistics:")
print(f"Minimum jumps removed: {min(jmps_removed)}")
print(f"Maximum jumps removed: {max(jmps_removed)}")
print(f"In average removed {sum(jmps_removed) / len(jmps_removed)} jumps")