"""Solve a model given as a string, then read status, values and objective."""

import pyminizinc as minizinc

model = minizinc.Model()
model.add_string(
    """
    set of int: S;
    var S: x;
    var S: y;
    constraint x < y;
    solve maximize x + y;
    """
)
model["S"] = {1, 5, 9}

gecode = minizinc.Solver.lookup("gecode")
result = minizinc.Instance(gecode, model).solve()

print("status:   ", result.status)
print("x, y:     ", result["x"], result["y"])
print("objective:", result.objective)
print("solution: ", result.solution)

assert result.status == minizinc.Status.OPTIMAL_SOLUTION
assert (result["x"], result["y"]) == (5, 9)
assert result.objective == 14
