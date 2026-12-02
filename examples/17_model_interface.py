"""Inspect a model's method, parameters and outputs before solving.

Model: rcpsp.mzn (MiniZinc Handbook), with no data yet.
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
instance = minizinc.Instance(
    minizinc.Solver.lookup("gecode"), minizinc.Model(MODELS / "rcpsp.mzn")
)

print("method:", instance.method)
print("inputs (parameters still missing):")
for name, typ in instance.input.items():
    print(f"  {name}: {typ}")
print("outputs:")
for name, typ in instance.output.items():
    print(f"  {name}: {typ}")

assert instance.method == minizinc.Method.MINIMIZE
assert set(instance.input) == {"n", "d", "m", "L", "res", "l", "pre", "maxt"}
assert "s" in instance.output

# Fields of the generated solution type follow from the outputs.
print("solution fields:", list(instance.output_type.__dataclass_fields__))
