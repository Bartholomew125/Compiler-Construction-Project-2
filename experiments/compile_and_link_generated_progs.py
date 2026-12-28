import json
from pathlib import Path

from odenc.langs import LangCond, LangCondFTO

root = Path(__file__).parent.parent
progs_path = root / "progs" / "generated_progs" / "programs.jsonl"

output_dir = Path(__file__).parent / "compiled_programs"
output_dir_before = output_dir / "before_fto"
output_dir_after = output_dir / "after_fto"

output_dir_before.mkdir(parents=True, exist_ok=True)
output_dir_after.mkdir(parents=True, exist_ok=True)

progs = []

with progs_path.open(mode="r", encoding="utf-8") as f:
    for line in f:
        prog = json.loads(line)["program"]

        progs.append(prog)

lang_cond = LangCond()
lang_cond_fto = LangCondFTO()

for i, prog in enumerate(progs):
    lang_cond.compile_and_link(prog, output_dir_before / f"prog_{i}")

    lang_cond_fto.compile_and_link(prog, output_dir_after / f"prog_{i}")