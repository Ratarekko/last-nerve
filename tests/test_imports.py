import importlib
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def modules():
    out = []
    for pkg in ("engine", "game"):
        for base, _, files in os.walk(os.path.join(ROOT, pkg)):
            for f in files:
                if f.endswith(".py") and f != "__init__.py":
                    rel = os.path.relpath(os.path.join(base, f), ROOT)[:-3]
                    out.append(rel.replace(os.sep, "."))
    return sorted(out)


@pytest.mark.parametrize("name", modules())
def test_module_imports(name):
    importlib.import_module(name)
