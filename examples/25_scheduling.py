"""Resource-constrained project scheduling with named tasks from Python.

Model: rcpsp.mzn (MiniZinc Handbook). The data is rcpsp_house.dzn, which
MiniZinc 2.11 rejects because it declares variables. It is given here from
Python instead.
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"

# task: (duration, [use of resource 1, 2, 3])
TASKS = {
    "foundations": (7, [0, 3, 1]),
    "interior_walls": (4, [3, 0, 1]),
    "exterior_walls": (3, [1, 2, 1]),
    "chimney": (3, [0, 1, 1]),
    "roof": (2, [2, 0, 1]),
    "doors": (2, [1, 0, 1]),
    "tiles": (3, [0, 0, 1]),
    "windows": (3, [0, 0, 1]),
}
LIMITS = [3, 3, 2]
PRECEDES = [
    ("foundations", "interior_walls"),
    ("foundations", "exterior_walls"),
    ("foundations", "chimney"),
    ("exterior_walls", "roof"),
    ("exterior_walls", "windows"),
    ("interior_walls", "doors"),
    ("chimney", "tiles"),
    ("roof", "tiles"),
]
names = list(TASKS)
index = {name: i + 1 for i, name in enumerate(names)}  # MiniZinc is 1-based

instance = minizinc.Instance(
    minizinc.Solver.lookup("gecode"), minizinc.Model(MODELS / "rcpsp.mzn")
)
instance["n"] = len(TASKS)
instance["d"] = [d for d, _ in TASKS.values()]
instance["m"] = len(LIMITS)
instance["L"] = LIMITS
instance["res"] = [[use[r] for _, use in TASKS.values()] for r in range(len(LIMITS))]
instance["l"] = len(PRECEDES)
instance["pre"] = [[index[a], index[b]] for a, b in PRECEDES]
instance["maxt"] = 25
result = instance.solve()

start = dict(zip(names, result["s"], strict=True))
end = {t: start[t] + TASKS[t][0] for t in TASKS}
makespan = max(end.values())
print(f"makespan {makespan} ({result.status})")
for t in sorted(TASKS, key=start.__getitem__):
    bar = " " * start[t] + "#" * TASKS[t][0]
    print(f"{t:>14} |{bar:<{makespan}}| {start[t]:>2}-{end[t]:<2}")

# Check the schedule independently of the solver.
assert all(end[a] <= start[b] for a, b in PRECEDES)
for r, limit in enumerate(LIMITS):
    for time in range(makespan):
        load = sum(u[r] for t, (_, u) in TASKS.items() if start[t] <= time < end[t])
        assert load <= limit
assert result.objective == makespan
