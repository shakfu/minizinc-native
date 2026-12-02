"""Stream solutions with ``async for``, and stop the solver early.

Model: knapsack_unbounded.mzn with knapsack2.dzn (MiniZinc Handbook).
"""

import asyncio
from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"


async def main() -> None:
    model = minizinc.Model(
        [MODELS / "knapsack_unbounded.mzn", MODELS / "knapsack2.dzn"]
    )
    instance = minizinc.Instance(minizinc.Solver.lookup("gecode"), model)

    # Each yielded Result holds one new solution. The last one holds no
    # solution, only the final status and statistics.
    seen = []
    async for result in instance.solutions(intermediate_solutions=True):
        if result.solution is not None:
            seen.append(result.objective)
            print(f"t={result.statistics['time']} objective={result.objective}")
        else:
            print("final status:", result.status)
    assert result.status == minizinc.Status.OPTIMAL_SOLUTION
    assert seen[-1] == 2625

    # Leaving the loop terminates the run; no solver process is left behind.
    async for result in instance.solutions(intermediate_solutions=True):
        if result.objective is not None and result.objective >= 1000:
            print("good enough:", result.objective, result["x"])
            break
    assert 1000 <= result.objective < 2625


asyncio.run(main())
