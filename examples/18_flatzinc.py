"""Compile an instance to FlatZinc without solving it.

Model: queens.mzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"

instance = minizinc.Instance(
    minizinc.Solver.lookup("gecode"), minizinc.Model(MODELS / "queens.mzn")
)
instance["n"] = 8

# flat() yields the FlatZinc file, the output model file and statistics.
# The files are deleted when the block exits.
with instance.flat() as (fzn, ozn, _stats):
    flatzinc = Path(fzn.name).read_text()

lines = flatzinc.splitlines()
declarations = [x for x in lines if x.startswith(("var ", "array "))]
constraints = [x for x in lines if x.startswith("constraint ")]
print(f"queens n=8: {len(declarations)} declarations, {len(constraints)} constraints")
for c in constraints[:3]:
    print("  ", c)
print("  ", lines[-1])

# Gecode supports all_different natively, so each alldifferent in the model
# stays one FlatZinc constraint.
assert sum("all_different" in c for c in constraints) == 3
assert lines[-1].startswith("solve ")
