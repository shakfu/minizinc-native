"""Set parameters and set variables map to Python sets.

Models: setselect.mzn and teamselect.mzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")

# Input: an array of set of int is a list of Python sets.
instance = minizinc.Instance(gecode, minizinc.Model(MODELS / "setselect.mzn"))
instance["n"] = 10
instance["k"] = 7
instance["s"] = [
    {1, 5, 6}, {2, 6, 7, 10}, {3, 6, 8}, {1, 2, 3},
    {2, 9, 10}, {5, 8, 10}, {7, 8, 10},
]  # fmt: skip
result = instance.solve()
x = result["x"]
print(f"x = {sorted(x)}, sum = {result.objective}")
assert isinstance(x, set)
assert all(len(x & s) <= 1 for s in instance["s"])
assert result.objective == sum(x) == 28

# Output: var set of int is a Python set.
result = minizinc.Instance(gecode, minizinc.Model(MODELS / "teamselect.mzn")).solve()
print(result.solution)
teams = [result[c] for c in ("Xavier", "Yuri", "Zena")]
assert all(isinstance(t, set) and len(t) == 6 for t in teams)
assert len(teams[0] & teams[1]) <= 2
assert result.objective == 114
