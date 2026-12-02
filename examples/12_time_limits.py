"""Run with a time limit and interpret the resulting status.

Models: shipping.mzn and square_pack.mzn (MiniZinc Handbook).
"""

from datetime import timedelta
from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")
Status = minizinc.Status

# Gecode needs about 5 s to prove optimality here. Stopped after 0.5 s, it
# reports its best solution so far as SATISFIED: found, not proved optimal.
model = minizinc.Model([MODELS / "shipping.mzn", MODELS / "shipping.dzn"])
result = minizinc.Instance(gecode, model).solve(time_limit=timedelta(seconds=0.5))
print(f"shipping: {result.status}, cost {result.objective}")
assert result.status in (Status.SATISFIED, Status.OPTIMAL_SOLUTION)

# This search fixes the area first and finds no solution in 0.5 s: the
# status is UNKNOWN, and the result holds no solution.
instance = minizinc.Instance(gecode, minizinc.Model(MODELS / "square_pack.mzn"))
instance["n"] = 14
result = instance.solve(time_limit=timedelta(seconds=0.5))
print(f"square_pack n=14: {result.status}, {len(result)} solutions")
assert not result.status.has_solution()

# The same model solves to optimality for a smaller n.
instance = minizinc.Instance(gecode, minizinc.Model(MODELS / "square_pack.mzn"))
instance["n"] = 6
result = instance.solve(time_limit=timedelta(seconds=10))
print(f"square_pack n=6: {result.status}, area {result.objective}")
print(result.solution)
assert result.status == Status.OPTIMAL_SOLUTION and result.objective == 99
