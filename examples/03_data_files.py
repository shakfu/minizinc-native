"""Combine one model with several .dzn data files.

Model: knapsack_unbounded.mzn (knapsack.mzn upstream) with knapsack0/1/2.dzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")

expected = {"knapsack0.dzn": 32, "knapsack1.dzn": 67, "knapsack2.dzn": 2625}

for data, best in expected.items():
    # A list of files: the model, then its data.
    model = minizinc.Model([MODELS / "knapsack_unbounded.mzn", MODELS / data])
    result = minizinc.Instance(gecode, model).solve()
    print(f"{data}: x={result['x']} profit={result.objective}")
    assert result.objective == best

# Files can also be added one at a time.
model = minizinc.Model()
model.add_file(MODELS / "aust_colord.mzn")
model.add_file(MODELS / "nc4.dzn")
result = minizinc.Instance(gecode, model).solve()
print(result.solution)
assert result.status == minizinc.Status.SATISFIED
