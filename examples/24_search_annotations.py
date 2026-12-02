"""Compare search strategies through solver statistics.

Model: the n-queens constraints of queens.mzn (MiniZinc Handbook), with the
solve item built for each strategy.
"""

import pyminizinc as minizinc

QUEENS = """
include "alldifferent.mzn";
int: n;
array[1..n] of var 1..n: q;
constraint alldifferent(q);
constraint alldifferent(i in 1..n)(q[i] + i);
constraint alldifferent(i in 1..n)(q[i] - i);
"""
STRATEGIES = [
    ("input_order", "indomain_min"),
    ("first_fail", "indomain_min"),
    ("first_fail", "indomain_median"),
]
gecode = minizinc.Solver.lookup("gecode")

nodes = {}
for var_choice, val_choice in STRATEGIES:
    model = minizinc.Model()
    model.add_string(QUEENS)
    model.add_string(f"solve :: int_search(q, {var_choice}, {val_choice}) satisfy;")
    instance = minizinc.Instance(gecode, model)
    instance["n"] = 20
    result = instance.solve()
    stats = result.statistics
    nodes[var_choice, val_choice] = stats["nodes"]
    print(
        f"{var_choice:>11} {val_choice:<15} nodes={stats['nodes']:>6}"
        f" failures={stats['failures']:>6} solveTime={stats['solveTime'].total_seconds():.3f}s"
    )
    assert result.status == minizinc.Status.SATISFIED

# Choosing the variable with the smallest domain first explores far fewer
# nodes than taking the variables in order.
assert nodes["first_fail", "indomain_min"] * 10 < nodes["input_order", "indomain_min"]
