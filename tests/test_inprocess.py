"""Drop-in behaviour of the minizinc-python API on the in-process driver.

The upstream suite in tests/compat covers the API itself. These tests cover
what the in-process driver must reproduce from a subprocess: termination,
interrupts, concurrency.
"""

import asyncio
import os
import signal
import threading
import time
from datetime import timedelta

import pytest

import minizinc_native as minizinc
from minizinc_native import InProcessDriver, Instance, Model, Solver, Status, _inprocess

posix_only = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

QUEENS = """
include "alldifferent.mzn";
int: n = 40;
array[1..n] of var 1..n: q;
constraint alldifferent(q);
constraint alldifferent([q[i] + i | i in 1..n]);
constraint alldifferent([q[i] - i | i in 1..n]);
"""


def instance(code: str) -> Instance:
    inst = Instance(Solver.lookup("gecode"))
    inst.add_string(code)
    return inst


def test_default_driver_is_in_process() -> None:
    driver = minizinc.default_driver
    assert isinstance(driver, InProcessDriver)
    assert driver.executable.exists()
    major, minor, patch = (int(p) for p in minizinc.MZN_VERSION.split("."))
    assert driver.parsed_version == (major, minor, patch)


def test_solve_typed_result() -> None:
    r = instance(
        "var 1..10: x; var 1..10: y; constraint x + y = 12; solve maximize x * y;"
    ).solve()
    assert r.status is Status.OPTIMAL_SOLUTION
    assert r.objective == 36
    assert (r["x"], r["y"]) == (6, 6)
    assert isinstance(r.statistics["solveTime"], timedelta)


def test_model_data_assignment() -> None:
    m = Model()
    m.add_string("int: n; var 1..n: x; solve maximize x;")
    m["n"] = 7
    assert Instance(Solver.lookup("gecode"), m).solve().objective == 7


@posix_only
def test_breaking_out_of_solutions_stops_the_run() -> None:
    async def take(n: int) -> int:
        seen = 0
        async for _ in instance(QUEENS).solutions(all_solutions=True):
            seen += 1
            if seen == n:
                break
        return seen

    t = time.perf_counter()
    assert asyncio.run(take(3)) == 3
    assert time.perf_counter() - t < 5
    deadline = time.monotonic() + 5
    while _inprocess._live and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not _inprocess._live


def test_concurrent_instances_are_serialised_correctly() -> None:
    async def all_of() -> list[int | float | None]:
        insts = [instance(f"var 1..{n}: x; solve maximize x;") for n in (3, 5, 9)]
        results = await asyncio.gather(*(i.solve_async() for i in insts))
        return [r.objective for r in results]

    assert asyncio.run(all_of()) == [3, 5, 9]


def test_time_limit() -> None:
    r = instance(QUEENS).solve(all_solutions=True, time_limit=timedelta(seconds=0.5))
    assert r.status is Status.SATISFIED
    assert r.solution


@posix_only
@pytest.mark.parametrize(
    "code",
    [
        pytest.param(QUEENS, id="during-solve"),
        pytest.param(
            "int: n = 5000; int: s = sum(i, j in 1..n)(i * j mod 7);"
            " var 0..s: x; constraint x = s;",
            id="during-compile",
        ),
    ],
)
def test_sigint_raises_keyboard_interrupt(code: str) -> None:
    # The run is on a worker thread here, unlike a direct _core.run call.
    inst = instance(code)
    _ = inst.method  # analyse now, so the signal lands in the real run
    timer = threading.Timer(1.0, os.kill, (os.getpid(), signal.SIGINT))
    timer.start()
    t = time.perf_counter()
    try:
        with pytest.raises(KeyboardInterrupt):
            inst.solve(all_solutions=code is QUEENS, time_limit=timedelta(seconds=30))
    finally:
        timer.cancel()
    assert time.perf_counter() - t < 5
