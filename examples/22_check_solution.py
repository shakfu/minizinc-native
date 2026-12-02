"""Verify a solution by solving again with its values fixed.

check_solution assigns the solution's values as data and asks a solver
whether the result is still consistent. It does not check optimality.

Model: stableroommates.mzn with sri6.dzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc
from pyminizinc.helpers import check_result, check_solution

MODELS = Path(__file__).parent / "models"
model = minizinc.Model([MODELS / "stableroommates.mzn", MODELS / "sri6.dzn"])
gecode = minizinc.Solver.lookup("gecode")
chuffed = minizinc.Solver.lookup("chuffed")

result = minizinc.Instance(gecode, model).solve()
pairs = [x for x in str(result.solution).splitlines() if x.startswith("(")]
print("pairs:", pairs)
# a[i] is the rank of agent i's partner in its preference list.
print("a =", result["a"])

# Check Gecode's solution with Chuffed.
assert check_result(model, result, chuffed)

# Swap the ranks of agents 1 and 2: the assignment is no longer stable.
a = list(result["a"])
a[0], a[1] = a[1], a[0]
ok = check_solution(model, {"a": a}, result.status, chuffed)
print("tampered a =", a, "valid:", ok)
assert not ok
