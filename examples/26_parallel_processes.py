"""Solve independent instances in parallel with worker processes.

One Python process runs one solve at a time (see 14_concurrency.py).
Separate processes each have their own MiniZinc and run in parallel.

Model: square_pack.mzn (MiniZinc Handbook).
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"


def smallest_area(n: int) -> tuple[int, int]:
    """Smallest rectangle area that holds squares of sizes 1..n."""
    instance = minizinc.Instance(
        minizinc.Solver.lookup("gecode"), minizinc.Model(MODELS / "square_pack.mzn")
    )
    instance["n"] = n
    result = instance.solve()
    assert result.status == minizinc.Status.OPTIMAL_SOLUTION
    return n, result.objective


# The guard is required: worker processes import this module.
if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        areas = dict(pool.map(smallest_area, range(4, 10)))
    for n, area in areas.items():
        print(f"n={n}: area {area}")
    assert areas == {4: 35, 5: 60, 6: 99, 7: 154, 8: 210, 9: 300}
