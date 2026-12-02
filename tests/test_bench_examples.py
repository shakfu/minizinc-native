"""Tests for scripts/bench_examples.py."""

import importlib.util
import json
import re
from pathlib import Path

import pyminizinc

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "bench_examples", ROOT / "scripts" / "bench_examples.py"
)
assert _spec is not None and _spec.loader is not None
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)


def test_rewrite_imports() -> None:
    source = (
        "import pyminizinc as minizinc\n"
        "from pyminizinc.dzn import parse_dzn\n"
        "# Gecode ships with pyminizinc.\n"
    )
    assert bench.rewrite_imports(source) == (
        "import minizinc\nfrom minizinc.dzn import parse_dzn\n"
        "# Gecode ships with pyminizinc.\n"
    )


def test_every_example_imports_only_rewritable_forms() -> None:
    for script in (ROOT / "examples").glob("[0-9]*.py"):
        rewritten = bench.rewrite_imports(script.read_text())
        code = [x for x in rewritten.splitlines() if not x.lstrip().startswith("#")]
        assert not any("import pyminizinc" in x for x in code), script.name


def test_chuffed_config_paths_are_absolute_and_exist() -> None:
    msc = next((pyminizinc.STDLIB_DIR / "solvers").glob("*chuffed*.msc"))
    config = bench.chuffed_config(msc)
    assert '"id": "org.chuffed.chuffed"' in config
    for key in ("mznlib", "executable"):
        match = re.search(rf'"{key}"\s*:\s*("(?:[^"\\]|\\.)*")', config)
        assert match is not None, key
        path = Path(json.loads(match[1]))
        assert path.is_absolute() and path.exists(), key
