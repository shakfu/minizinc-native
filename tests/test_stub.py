"""The committed _core.pyi matches the compiled extension."""

import subprocess
import sys
from pathlib import Path

import pytest

STUB = Path(__file__).resolve().parent.parent / "src" / "pyminizinc" / "_core.pyi"


def test_stub_is_current(tmp_path: Path) -> None:
    # Wheel-test environments install no dev group.
    pytest.importorskip("nanobind.stubgen")
    fresh = tmp_path / "_core.pyi"
    subprocess.run(
        [sys.executable, "-m", "nanobind.stubgen", "-q", "-m", "pyminizinc._core",
         "-o", str(fresh)],
        check=True,
    )  # fmt: skip
    assert fresh.read_text() == STUB.read_text(), "run `make stubs`"
