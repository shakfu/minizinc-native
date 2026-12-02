"""Solve one model for several parameter values; handle UNSATISFIABLE.

Model: aust_colord.mzn (MiniZinc Handbook). Finds the fewest colours that
colour the map of Australia.
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")
model = minizinc.Model(MODELS / "aust_colord.mzn")

# A parameter can be assigned once per Instance. Each Instance copies the
# model, so the model itself stays unassigned.
for nc in range(1, 5):
    instance = minizinc.Instance(gecode, model)
    instance["nc"] = nc
    result = instance.solve()
    print(f"nc={nc}: {result.status}")
    if result.status.has_solution():
        break

assert nc == 3
assert result.status == minizinc.Status.SATISFIED
