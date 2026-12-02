"""Collect every improving solution of an optimisation problem.

Model: knapsack_unbounded.mzn with knapsack2.dzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
model = minizinc.Model([MODELS / "knapsack_unbounded.mzn", MODELS / "knapsack2.dzn"])
instance = minizinc.Instance(minizinc.Solver.lookup("gecode"), model)

result = instance.solve(intermediate_solutions=True)
objectives = [s.objective for s in result.solution]
print("objectives:", objectives)
print("final x:   ", result[-1, "x"])
print("objective: ", result.objective)  # the last solution's objective

assert result.status == minizinc.Status.OPTIMAL_SOLUTION
assert objectives == sorted(objectives) and len(objectives) > 1
assert result.objective == objectives[-1] == 2625
