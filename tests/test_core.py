"""Tests for the extension module `pyminizinc._core` and the bundled solver."""

import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

import pyminizinc as minizinc
from pyminizinc import _core

COMPILE = [
    "-c",
    "--solver",
    "org.minizinc.mzn-fzn",
    "--output-fzn-to-stdout",
    "--no-output-ozn",
]

# 40-queens: all solutions take far longer than any test timeout.
QUEENS = """
include "alldifferent.mzn";
int: n = 40;
array[1..n] of var 1..n: q;
constraint alldifferent(q);
constraint alldifferent([q[i] + i | i in 1..n]);
constraint alldifferent([q[i] - i | i in 1..n]);
"""

# Compilation alone takes several seconds (n^2 evaluations).
SLOW_COMPILE = (
    "int: n = 5000; int: s = sum(i, j in 1..n)(i * j mod 7);"
    " var 0..s: x; constraint x = s;"
)

posix_only = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def cancel_after(delay: float) -> _core.CancelToken:
    token = _core.CancelToken()
    timer = threading.Timer(delay, token.cancel)
    timer.daemon = True
    timer.start()
    return token


# --- run ---------------------------------------------------------------------


def test_version() -> None:
    code, out, err = minizinc.run(["--version"])
    assert code == 0
    assert f"version {minizinc.MZN_VERSION}" in out
    assert err == ""


def test_stdlib_shipped() -> None:
    assert (minizinc.STDLIB_DIR / "std" / "stdlib.mzn").is_file()
    code, out, _ = minizinc.run(["--config-dirs"])
    assert code == 0
    if "MZN_STDLIB_DIR" not in os.environ:
        assert Path(json.loads(out)["mznStdlibDir"]) == minizinc.STDLIB_DIR


def test_import_leaves_environment_alone() -> None:
    # minizinc subprocesses (e.g. minizinc-python's driver) must not inherit
    # this package's stdlib.
    env = {k: v for k, v in os.environ.items() if k != "MZN_STDLIB_DIR"}
    code = "import os, pyminizinc; print('MZN_STDLIB_DIR' in os.environ)"
    out = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert out.strip() == "False"


def test_run_compiles_to_flatzinc() -> None:
    code, out, _ = minizinc.run(
        COMPILE, "var 1..3: x; constraint x > 1; solve maximize x;"
    )
    assert code == 0
    assert "var 2..3: x" in out
    assert "maximize x" in out


def test_run_streams_lines_to_callback() -> None:
    lines: list[str] = []
    code, out, _ = minizinc.run(["--version"], on_stdout=lines.append)
    assert code == 0
    assert out == ""  # not collected when a callback is given
    assert len(lines) == 2
    assert all(line.endswith("\n") for line in lines)


def test_run_bad_option_reports_nonzero() -> None:
    code, _, err = minizinc.run(["--no-such-flag"])
    assert code == 1
    assert "no-such-flag" in err


def test_run_callback_exception_propagates() -> None:
    def boom(_: str) -> None:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        minizinc.run(["--version"], on_stdout=boom)


def test_run_concurrent_threads() -> None:
    # Asserts in a worker thread do not fail the test; check results here.
    results: list[tuple[int, int, str]] = []

    def work(i: int) -> None:
        code, out, _ = minizinc.run(COMPILE, f"var 1..{i + 2}: x; solve maximize x;")
        results.append((i, code, out))

    threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(i for i, _, _ in results) == list(range(8))
    for i, code, out in results:
        assert code == 0
        assert f"var 1..{i + 2}: x" in out


def test_infinite_recursion_is_an_error() -> None:
    # The CLI relies on a SIGSEGV handler here; in-process the stack guard
    # turns it into an error and the interpreter survives.
    model = "test f(int: x) = f(x + 1);\nint: y = f(1);\n"
    for _ in range(2):
        code, out, _ = minizinc.run(["--json-stream", "--solver", "gecode"], model)
        assert code == 1
        assert "stack overflow" in json.loads(out.splitlines()[0])["message"]


def test_deep_finite_recursion_still_works() -> None:
    model = (
        "function int: f(int: x) = if x = 0 then 0 else 1 + f(x - 1) endif;\n"
        "int: y = f(2000);\noutput [show(y)];\n"
    )
    code, out, err = minizinc.run(["--solver", "gecode"], model)
    assert code == 0, (out, err)
    assert out.startswith("2000")


def test_recursion_depth_independent_of_caller_stack() -> None:
    # A 1 MiB caller stack, as on python.exe's main thread, must not lower it.
    model = (
        "function int: f(int: x) = if x = 0 then 0 else 1 + f(x - 1) endif;\n"
        "int: y = f(2000);\noutput [show(y)];\n"
    )
    results = []
    old = threading.stack_size(1024 * 1024)
    try:
        t = threading.Thread(
            target=lambda: results.append(minizinc.run(["--solver", "gecode"], model))
        )
        t.start()
        t.join()
    finally:
        threading.stack_size(old)
    code, out, err = results[0]
    assert code == 0, (out, err)
    assert out.startswith("2000")


# --- cancellation ------------------------------------------------------------


def test_cancel_before_start() -> None:
    token = _core.CancelToken()
    token.cancel()
    assert token.cancelled
    assert minizinc.run(["--version"], cancel=token)[0] == _core.CANCELLED


def test_cancel_during_compilation() -> None:
    t = time.perf_counter()
    code, _, _ = minizinc.run(
        ["--solver", "gecode"], SLOW_COMPILE, cancel=cancel_after(0.3)
    )
    assert code == _core.CANCELLED
    assert time.perf_counter() - t < 2


@posix_only
@pytest.mark.parametrize("solver", ["gecode", "chuffed"])
def test_cancel_during_solve(solver: str) -> None:
    t = time.perf_counter()
    code, _, _ = minizinc.run(
        ["--solver", solver, "-a"],
        QUEENS,
        on_stdout=lambda _: None,
        cancel=cancel_after(0.5),
    )
    assert code == _core.CANCELLED
    assert time.perf_counter() - t < 5


@posix_only
def test_sigint_during_solve_raises_keyboard_interrupt() -> None:
    timer = threading.Timer(1.0, os.kill, (os.getpid(), signal.SIGINT))
    timer.start()
    try:
        with pytest.raises(KeyboardInterrupt):
            minizinc.run(
                ["--solver", "gecode", "-a", "--time-limit", "30000"],
                QUEENS,
                on_stdout=lambda _: None,
            )
    finally:
        timer.cancel()


# --- bundled Gecode ----------------------------------------------------------


# Bundled solver id -> config and library names.
BUNDLED = {"org.gecode.gecode": "gecode", "org.chuffed.chuffed": "chuffed"}


@pytest.mark.parametrize("solver_id", list(BUNDLED))
def test_bundled_solver_is_selected(solver_id: str) -> None:
    # On equal id and version MiniZinc takes the first config found. The
    # bundled directory precedes system ones, but not MZN_SOLVER_PATH or
    # ~/.minizinc/solvers.
    code, out, _ = minizinc.run(["--solvers-json"])
    assert code == 0
    configs = [s for s in json.loads(out) if s["id"] == solver_id]
    assert configs
    info = configs[0]["extraInfo"]
    name = BUNDLED[solver_id]
    assert Path(info["configFile"]) == minizinc.STDLIB_DIR / "solvers" / f"{name}.msc"
    assert "executable" in info, f"{name}.msc executable did not resolve"
    exe = Path(info["executable"])
    assert exe.parent == minizinc.STDLIB_DIR.parent.parent / "bin"
    assert exe.stem == f"fzn-{name}"
    assert os.access(exe, os.X_OK)
    # mznlib is resolved lexically, so MiniZinc accepts a missing directory.
    mznlib = Path(info["mznlib"])
    assert mznlib == minizinc.STDLIB_DIR / name
    assert mznlib.is_dir()


@pytest.mark.parametrize("solver", ["gecode", "chuffed"])
def test_bundled_solver_solves(solver: str) -> None:
    code, out, _ = minizinc.run(
        ["--json-stream", "--output-mode", "json", "--solver", solver],
        "var 1..10: x; var 1..10: y; constraint x + y = 12; solve maximize x * y;",
    )
    assert code == 0
    messages = [json.loads(line) for line in out.splitlines()]
    assert {"type": "status", "status": "OPTIMAL_SOLUTION"} in messages


def test_bundled_gecode_has_no_mpfr() -> None:
    # Built without MPFR: transcendental float constraints are unavailable.
    # fzn-gecode reports it on stderr; stdout carries the ERROR status.
    code, out, err = minizinc.run(
        ["--json-stream", "--solver", "gecode"],
        "var 0.0..1.0: f; constraint sin(f) > 0.5;",
    )
    assert code == 1
    assert '"status": "ERROR"' in out
    assert "float_sin" in err


def test_solution_checker_uses_linked_gecode(tmp_path: Path) -> None:
    (tmp_path / "m.mzn").write_text("var 1..5: x;\n")
    (tmp_path / "m.mzc.mzn").write_text('output ["CHECKED"];\n')
    code, out, _ = minizinc.run(
        [
            "--json-stream",
            "--solver",
            "gecode",
            str(tmp_path / "m.mzn"),
            str(tmp_path / "m.mzc.mzn"),
        ]
    )
    assert code == 0
    checker = next(
        m for m in map(json.loads, out.splitlines()) if m["type"] == "checker"
    )
    assert checker["output"]["raw"] == "CHECKED"
