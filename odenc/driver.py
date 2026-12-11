import subprocess as sp
import tempfile
from pathlib import Path

from odenc.x86_ast import X86Program


def assemble_into_object(x86prog: X86Program, output: Path):
    with tempfile.NamedTemporaryFile(
        suffix=".s", mode="w", encoding="ascii", delete_on_close=False
    ) as fout:
        fout.write(str(x86prog))
        fout.write('\n.section .note.GNU-stack,"",@progbits\n')
        fout.close()
        sp.check_output(["as", fout.name, "-o", output])


def assemble_and_link(x86prog: X86Program, output: Path):
    with tempfile.NamedTemporaryFile(suffix=".o", delete_on_close=False) as fout:
        fout.close()
        tmp_obj_path = fout.name
        assemble_into_object(x86prog, tmp_obj_path)

        runtime = Path(__file__).absolute().parent.parent / "runtime" / "runtime.o"
        sp.check_output(["gcc", tmp_obj_path, runtime, "-o", output])
