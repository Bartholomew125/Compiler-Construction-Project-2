import json
import unittest
from pathlib import Path
from typing import Any

from odenc.ast import AstNode
from odenc.langs import Language

from dataclasses import fields, is_dataclass
from typing import Any

class MyTestCase(unittest.TestCase):
    def assertDeepEqual(self, v1: Any, v2: Any) -> None:
        d1 = self._to_plain(v1)
        d2 = self._to_plain(v2)
        print(d1)
        print(d2)
        self.assertDictEqual(d1, d2)

    def _to_plain(self, a: Any) -> Any:
        if is_dataclass(a) and not isinstance(a, type):
            return {
                "__type__": type(a).__name__,
                **{f.name: self._to_plain(getattr(a, f.name)) for f in fields(a)},
            }
        if isinstance(a, list):
            return [self._to_plain(e) for e in a]
        if isinstance(a, tuple):
            return tuple(self._to_plain(e) for e in a)
        if isinstance(a, dict):
            return {k: self._to_plain(v) for k, v in a.items()}
        return a


def search_test_programs_for(language: Language | str):
    if not isinstance(language, str):
        language = language.name()

    lang_dir = Path(__file__).absolute().parent.parent / "progs" / language
    assert lang_dir.exists()
    prog_file_paths = set(lang_dir.glob("*.odc"))

    inherit = lang_dir / "inherit"
    if inherit.exists():
        with open(inherit, "r") as fin:
            languages = [x.strip() for x in fin if x]

        for lang in languages:
            inherited_files = search_test_programs_for(lang)
            prog_file_paths.update(inherited_files)

    return sorted(prog_file_paths)


def load_test_program(path: Path):
    with open(path, "r") as f:
        lines = f.readlines()

    result = {}
    if len(lines) >= 1 and lines[0].startswith("// TEST"):
        test_line = lines.pop(0).strip()
        test = json.loads(test_line[7:])
        assert isinstance(test, dict)
        assert "code" not in test
        assert "path" not in test
        result = test

    if "in" not in result:
        result["in"] = []
    if "expected_out" not in result:
        result["expected_out"] = []

    result["path"] = path
    result["code"] = "\n".join([line.strip() for line in lines])

    return result
