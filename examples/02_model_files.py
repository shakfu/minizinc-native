"""Load a model from a .mzn file and read its output item and statistics.

Model: aust_color.mzn (MiniZinc Handbook, map colouring of Australia).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"

model = minizinc.Model(MODELS / "aust_color.mzn")
result = minizinc.Instance(minizinc.Solver.lookup("gecode"), model).solve()

# str() of a solution is the text of the model's output item.
print(result.solution)

# Every output variable is also a field of the solution.
regions = ["wa", "nt", "sa", "q", "nsw", "v", "t"]
print({r: result[r] for r in regions})

stats = result.statistics
print(f"nodes={stats['nodes']} failures={stats['failures']} time={stats['time']}")

neighbours = [
    ("wa", "nt"), ("wa", "sa"), ("nt", "sa"), ("nt", "q"), ("sa", "q"),
    ("sa", "nsw"), ("sa", "v"), ("q", "nsw"), ("nsw", "v"),
]  # fmt: skip
assert all(result[a] != result[b] for a, b in neighbours)
