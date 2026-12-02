"""Check each solution with a MiniZinc solution checker (.mzc.mzn).

The checker declares the model's output variables as parameters. MiniZinc
runs it on every solution. solution.check() returns the checker's output.

Model: knapsack_unbounded.mzn with knapsack2.dzn (MiniZinc Handbook).
Checker: knapsack_unbounded.mzc.mzn (written for these examples).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
model = minizinc.Model(
    [
        MODELS / "knapsack_unbounded.mzn",
        MODELS / "knapsack2.dzn",
        MODELS / "knapsack_unbounded.mzc.mzn",
    ]
)
result = minizinc.Instance(minizinc.Solver.lookup("gecode"), model).solve(
    intermediate_solutions=True
)

for solution in result.solution:
    print(f"objective {solution.objective:>4}: {solution.check().strip()}")
assert all(s.check().startswith("CORRECT") for s in result.solution)
