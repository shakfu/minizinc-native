"""Run the minizinc command line in-process with ``minizinc.run``.

``run(args, model)`` takes the arguments of the ``minizinc`` executable and
returns ``(exit_code, stdout, stderr)``. ``model`` is model source text.

Model: knapsack_unbounded.mzn with knapsack1.dzn (MiniZinc Handbook).
"""

import json
from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"

print("bundled MiniZinc", minizinc.MZN_VERSION, "stdlib at", minizinc.STDLIB_DIR)

code, out, _ = minizinc.run(["--version"])
print(out.strip())
assert code == 0 and minizinc.MZN_VERSION in out

# Machine-readable list of solver configurations.
code, out, _ = minizinc.run(["--solvers-json"])
ids = {s["id"] for s in json.loads(out)}
print(
    "solvers include gecode and chuffed:",
    {"org.gecode.gecode", "org.chuffed.chuffed"} <= ids,
)

# Files and flags, as on the command line.
args = [
    "--solver",
    "gecode",
    str(MODELS / "knapsack_unbounded.mzn"),
    str(MODELS / "knapsack1.dzn"),
]
code, out, err = minizinc.run(args)
print(out)
assert code == 0 and "x = [1, 2, 0]" in out

# Model text plus data with -D, all solutions with -a.
code, out, _ = minizinc.run(
    ["--solver", "chuffed", "-a", "-D", "n = 3;"],
    model="int: n; var 1..n: x; var 1..n: y; constraint x < y;",
)
print(out)
assert out.count("----------") == 3 and "==========" in out

# on_stdout receives each output line as it is written, instead of
# collecting it.
lines: list[str] = []
code, out, _ = minizinc.run(
    ["--solver", "gecode", "-a", "--intermediate"],
    model="var 1..5: x; solve maximize x;",
    on_stdout=lines.append,
)
print("streamed:", [line.strip() for line in lines])
assert out == "" and any("x = 5" in line for line in lines)

# Errors are reported through the exit code and stderr.
code, _, err = minizinc.run(["--solver", "gecode"], model="var int: x; constraint x >;")
print(f"exit code {code}:", err.strip().splitlines()[-1])
assert code != 0
