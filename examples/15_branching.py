"""Ask what-if questions with Instance.branch().

A branch is a child instance. Constraints added to it do not affect the
parent, which stays locked until the branch closes.

Model: photo.mzn with photo.dzn (MiniZinc Handbook). Five people stand in a
row; the objective sums how much neighbours like each other.
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
model = minizinc.Model([MODELS / "photo.mzn", MODELS / "photo.dzn"])
photo = minizinc.Instance(minizinc.Solver.lookup("gecode"), model)

base = photo.solve()
print(f"best: order {base['y']}, score {base.objective}")

# What if person 4 must stand at one end of the row?
with photo.branch() as child:
    child.add_string("constraint y[1] = 4 \\/ y[5] = 4;")
    end = child.solve()
    print(f"4 at an end: order {end['y']}, score {end.objective}")
    assert end["y"][0] == 4 or end["y"][-1] == 4

    # Branches nest: additionally, 1 and 3 must not stand side by side.
    with child.branch() as grandchild:
        grandchild.add_string("constraint forall(i in 1..4)({y[i], y[i+1]} != {1, 3});")
        apart = grandchild.solve()
        print(f"... and 1, 3 apart: order {apart['y']}, score {apart.objective}")

assert base.objective >= end.objective >= apart.objective

# The parent is unchanged.
assert photo.solve().objective == base.objective
