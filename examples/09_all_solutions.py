"""Find all solutions, or the first n, and index into a multi-solution Result.

Models: queens.mzn and langford.mzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")
queens = minizinc.Model(MODELS / "queens.mzn")

instance = minizinc.Instance(gecode, queens)
instance["n"] = 6
result = instance.solve(all_solutions=True)
print(f"6-queens: {len(result)} solutions, status {result.status}")
# With several solutions, result[i] is solution i and result[i, name] a field.
for i in range(len(result)):
    print("  q =", result[i, "q"])
assert result.status == minizinc.Status.ALL_SOLUTIONS
assert len(result) == 4

instance = minizinc.Instance(gecode, queens)
instance["n"] = 8
result = instance.solve(nr_solutions=3)
print(f"8-queens: first {len(result)} solutions, status {result.status}")
assert result.status == minizinc.Status.SATISFIED
assert len(result) == 3

instance = minizinc.Instance(gecode, minizinc.Model(MODELS / "langford.mzn"))
instance["n"] = 4
instance["m"] = 2
result = instance.solve(all_solutions=True)
for solution in result.solution:
    print("Langford (2,4):", str(solution).splitlines()[1])
# The two solutions are reverses of each other.
assert len(result) == 2
