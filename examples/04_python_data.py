"""Pass model parameters from Python instead of a .dzn file.

Model: simple-prod-planning.mzn (MiniZinc Handbook). The data here is the
same as simple-prod-planning.dzn, so both runs give the same profit.
"""

from pathlib import Path

import numpy as np

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")

# Reference run with the .dzn file.
model = minizinc.Model(
    [MODELS / "simple-prod-planning.mzn", MODELS / "simple-prod-planning.dzn"]
)
from_dzn = minizinc.Instance(gecode, model).solve()

# Same data from Python. A list of lists is a 2-d array, a list of str an
# array of string. numpy arrays and scalars are converted the same way.
instance = minizinc.Instance(
    gecode, minizinc.Model(MODELS / "simple-prod-planning.mzn")
)
instance["nproducts"] = 2
instance["profit"] = [400, 450]
instance["pname"] = ["banana-cake", "chocolate-cake"]
instance["nresources"] = np.int64(5)
instance["capacity"] = np.array([4000, 6, 2000, 500, 500])
instance["rname"] = ["flour", "banana", "sugar", "butter", "cocoa"]
instance["consumption"] = np.array(
    [
        [250, 2, 75, 100, 0],
        [200, 0, 150, 150, 75],
    ]
)
from_python = instance.solve()

print(from_python.solution)
print("produce:", from_python["produce"], "used:", from_python["used"])
assert from_python.objective == from_dzn.objective == 1700
