"""Read .dzn data into Python. Needs the dzn extra: pip install pyminizinc[dzn].

Data: knapsack1.dzn and jobshop_data.dzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"

try:
    from pyminizinc.dzn import parse_dzn
except ImportError:
    raise SystemExit("skipped: install pyminizinc[dzn] for DZN parsing") from None

# parse_dzn takes a Path or a string of DZN.
data = parse_dzn(MODELS / "jobshop_data.dzn")
print(data)
assert data["d"][0] == [3, 3, 4, 4]
assert parse_dzn("s = {1, 3}; f = 2.5;") == {"s": {1, 3}, "f": 2.5}

# add_file(..., parse_data=True) also makes the values readable in Python.
model = minizinc.Model(MODELS / "knapsack_unbounded.mzn")
model.add_file(MODELS / "knapsack1.dzn", parse_data=True)
print("capacity:", model["capacity"], "sizes:", model["size"])
assert model["capacity"] == 18

result = minizinc.Instance(minizinc.Solver.lookup("gecode"), model).solve()
used = sum(s * x for s, x in zip(model["size"], result["x"], strict=True))
print(f"x = {result['x']} uses {used} of {model['capacity']}")
assert used <= model["capacity"]
