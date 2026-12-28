= 15:30 28 December : Claude Sonnet 5.6
== Prompt
I have the following python function for converting anything (specifically used for dataclasses) into a dictionary, such that it can be easily compared with unittests own assertDictEqual method.

```python
def _to_dict(self, a: Any, prefix: str = "") -> dict[str, Any]:
    res = {}
    for k, v in a.__dict__.items():
        if isinstance(v, AstNode):
            res.update(self._to_dict(v, prefix + k + "."))
        elif isinstance(v, list):
            for i, e in enumerate(v):
                if isinstance(e, str):
                    res[prefix + k + f"[{i}]"] = e
                else:
                    res.update(self._to_dict(e, prefix + k + f"[{i}]."))
        elif isinstance(v, dict):
            for vv in v.values():
                res.update(self._to_dict(vv, prefix + k + "."))
        else:
            res[prefix + k] = v
    return res
```

However, it does not perform as  expected, sometimes the prefixes seem wrong, and values are duplicated. Is there a better way of doing this kind of comparison?
It is for this project, not possible to change eq=True for the dataclasses.

== Response
Yes: don't flatten. Convert to nested plain dicts and lists, and let `unittest` produce the diff.

```python
from dataclasses import fields, is_dataclass
from typing import Any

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
```

```python
self.assertDictEqual(self._to_plain(expected), self._to_plain(actual))
```

This works with `eq=False`, since no dataclass instances are compared directly.

Problems in your version:
- Dict keys are dropped from the prefix, so entries in the same dict can overwrite each other.
- It crashes on non-string primitives in lists or dicts, and on nested lists.
- Dataclasses that don't subclass `AstNode` aren't recursed into when they're direct fields.
- Empty lists and dicts disappear, and class types are ignored, so different trees can compare equal.

I can't see the cause of the duplicated values in this function alone. One possibility is that the same object is referenced from several fields, which would correctly appear once per path.

`fields()` only includes declared dataclass fields. If you set extra attributes on `self`, they won't be compared.
