#!/usr/bin/env python3
"""Time each script in examples/ under pyminizinc and under minizinc-python.

minizinc-python runs the `minizinc` executable on PATH as a subprocess. It
is installed with uv into a temporary venv, and each example is run with its
import rewritten. Both sides use pyminizinc's bundled Chuffed, through
MZN_SOLVER_PATH, so Chuffed results compare one binary. Gecode is whatever
each side finds. Prints a Markdown report. Requires `minizinc` and `uv`.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
VERSIONS = (
    "import sys, minizinc as m; "
    "print(getattr(m, '__version__', '?'), m.Solver.lookup('gecode').version)"
)


def rewrite_imports(source: str) -> str:
    """Make an example import minizinc-python instead of pyminizinc."""
    source = source.replace("import pyminizinc as minizinc", "import minizinc")
    return source.replace("from pyminizinc.", "from minizinc.")


def chuffed_config(msc: Path) -> str:
    """Return the solver config in `msc` with its relative paths made absolute.

    The text is edited, not parsed: MiniZinc accepts trailing commas in
    .msc files, which `json` rejects.
    """

    def absolute(match: re.Match[str]) -> str:
        path = (msc.parent / json.loads(match[2])).resolve()
        return f"{match[1]}{json.dumps(str(path))}"

    text, count = re.subn(
        r'("(?:mznlib|executable)"\s*:\s*)("(?:[^"\\]|\\.)*")',
        absolute,
        msc.read_text(),
    )
    assert count == 2, f"{msc}: expected mznlib and executable"
    return text


def run(cmd: list[str], env: dict[str, str] | None = None) -> str:
    """Run `cmd`, returning stdout. Raises CalledProcessError on failure."""
    return subprocess.run(
        cmd, env=env, check=True, capture_output=True, text=True
    ).stdout


def median_seconds(
    cmd: list[str], env: dict[str, str], runs: int, warmup: int
) -> float:
    times = []
    for i in range(warmup + runs):
        start = time.perf_counter()
        subprocess.run(cmd, env=env, check=True, capture_output=True)
        if i >= warmup:
            times.append(time.perf_counter() - start)
    return statistics.median(times)


def failure(cmd: list[str], env: dict[str, str]) -> str | None:
    """Run `cmd` once. Return the last line of stderr if it fails."""
    proc = subprocess.run(cmd, check=False, env=env, capture_output=True, text=True)
    if proc.returncode == 0:
        return None
    lines = proc.stderr.strip().splitlines() or [f"exit code {proc.returncode}"]
    return lines[-1]


def venv_python(venv: Path) -> Path:
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=1)
    args = parser.parse_args()

    for tool in ("minizinc", "uv"):
        if shutil.which(tool) is None:
            print(f"error: `{tool}` not found on PATH", file=sys.stderr)
            return 2

    import pyminizinc

    with tempfile.TemporaryDirectory(prefix="bench_examples_") as tmp_name:
        tmp = Path(tmp_name)
        venv = tmp / "venv"
        run(["uv", "venv", "-q", "--python", sys.executable, str(venv)])
        upstream_py = str(venv_python(venv))
        run(["uv", "pip", "install", "-q", "--python", upstream_py,
             "minizinc", "numpy", "lark"])  # fmt: skip

        solvers = tmp / "solvers"
        solvers.mkdir()
        bundled = next((pyminizinc.STDLIB_DIR / "solvers").glob("*chuffed*.msc"))
        (solvers / "chuffed.msc").write_text(chuffed_config(bundled))

        rewritten = tmp / "examples"
        shutil.copytree(EXAMPLES / "models", rewritten / "models")
        scripts = sorted(EXAMPLES.glob("[0-9]*.py"))
        for script in scripts:
            (rewritten / script.name).write_text(rewrite_imports(script.read_text()))

        ours_env = dict(os.environ)
        theirs_env = dict(os.environ, MZN_SOLVER_PATH=str(solvers))
        ours_py = sys.executable

        cli_version = run(["minizinc", "--version"]).splitlines()[0].split()[-1]
        mp_version, their_gecode = run(
            [upstream_py, "-c", VERSIONS], theirs_env
        ).split()
        our_gecode = pyminizinc.Solver.lookup("gecode").version

        print("| | pyminizinc | minizinc-python |")
        print("|-|-|-|")
        print(f"| package | {pyminizinc.__version__} | {mp_version} |")
        print(
            f"| MiniZinc | {pyminizinc.MZN_VERSION} (in-process) | {cli_version} (`minizinc` subprocess) |"
        )
        print(f"| Gecode | {our_gecode} (bundled) | {their_gecode} |")
        print()
        print(f"Python {platform.python_version()}, {platform.platform()}.")
        print(f"Median wall time of {args.runs} runs after {args.warmup} warmup.")
        print()
        print("| example | pyminizinc (s) | minizinc-python (s) | ratio |")
        print("|-|-:|-:|-:|")

        rows = [("import", [ours_py, "-c", "import pyminizinc"],
                 [upstream_py, "-c", "import minizinc"])]  # fmt: skip
        rows += [
            (s.stem, [ours_py, str(s)], [upstream_py, str(rewritten / s.name)])
            for s in scripts
        ]
        total_ours = total_theirs = 0.0
        broken = False
        for name, ours_cmd, theirs_cmd in rows:
            if error := failure(ours_cmd, ours_env):
                print(f"| {name} | failed: {error} | | |")
                broken = True
                continue
            if error := failure(theirs_cmd, theirs_env):
                print(f"| {name} | | n/a: {error} | |")
                continue
            ours = median_seconds(ours_cmd, ours_env, args.runs, args.warmup)
            theirs = median_seconds(theirs_cmd, theirs_env, args.runs, args.warmup)
            if name != "import":
                total_ours += ours
                total_theirs += theirs
            print(f"| {name} | {ours:.3f} | {theirs:.3f} | {theirs / ours:.2f} |")
        if total_ours:
            print(
                f"| **total** | **{total_ours:.2f}** | **{total_theirs:.2f}**"
                f" | **{total_theirs / total_ours:.2f}** |"
            )
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
