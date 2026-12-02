"""Look up solvers, inspect their configuration, and pass solver options.

Model: jobshop.mzn with jobshop_data.dzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
model = minizinc.Model([MODELS / "jobshop.mzn", MODELS / "jobshop_data.dzn"])

# Gecode and Chuffed ship with pyminizinc. Lookup accepts a tag or an id.
gecode = minizinc.Solver.lookup("gecode")
chuffed = minizinc.Solver.lookup("org.chuffed.chuffed")

for solver in (gecode, chuffed):
    print(f"{solver.name} {solver.version} ({solver.id})")
    print("  tags:     ", solver.tags)
    print("  stdFlags: ", solver.stdFlags)  # e.g. -a all, -f free search
    print("  extra:    ", [flag[0] for flag in solver.extraFlags][:6], "...")

    result = minizinc.Instance(solver, model).solve()
    print(f"  makespan {result.objective}, {result.status}")
    assert result.objective == 17

# Standard options are keyword arguments. free_search lets the solver
# ignore the model's search annotation; random_seed fixes randomised search.
result = minizinc.Instance(chuffed, model).solve(free_search=True, random_seed=42)
print("chuffed free search:", result.objective)

# Other flags pass through **kwargs, without the leading "--". Booleans
# toggle a flag; other values follow it.
result = minizinc.Instance(gecode, model).solve(
    restart="luby", **{"restart-base": 100}, random_seed=1
)
print("gecode with luby restarts:", result.objective)
assert result.objective == 17

# Unknown tags raise LookupError with the list of available ones.
try:
    minizinc.Solver.lookup("no-such-solver")
except LookupError as err:
    print("LookupError:", str(err)[:60], "...")
