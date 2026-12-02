"""Solve several instances from asyncio tasks or threads.

pyminizinc runs one solve at a time per process. Concurrent calls are
correct but queue; use processes for parallel speed-up.

Model: knapsack_unbounded.mzn with knapsack0/1/2.dzn (MiniZinc Handbook).
"""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
DATA = ["knapsack0.dzn", "knapsack1.dzn", "knapsack2.dzn"]
EXPECTED = [32, 67, 2625]
gecode = minizinc.Solver.lookup("gecode")


def instance(data: str) -> minizinc.Instance:
    model = minizinc.Model([MODELS / "knapsack_unbounded.mzn", MODELS / data])
    return minizinc.Instance(gecode, model)


async def solve_all() -> list[minizinc.Result]:
    return await asyncio.gather(*(instance(d).solve_async() for d in DATA))


results = asyncio.run(solve_all())
print("asyncio.gather:", [r.objective for r in results])
assert [r.objective for r in results] == EXPECTED

with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(lambda d: instance(d).solve(), DATA))
print("threads:       ", [r.objective for r in results])
assert [r.objective for r in results] == EXPECTED
