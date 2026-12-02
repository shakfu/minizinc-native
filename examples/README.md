# Examples

Each script runs on its own and checks its results with `assert`:

```sh
uv run python examples/01_quickstart.py
```

`tests/test_examples.py` runs all of them under `make test`. `04_python_data.py` needs `numpy`, and `21_dzn.py` needs the `dzn` extra. Both are in the dev dependency group.

## Index

| Script | Shows | Model |
|-|-|-|
| `01_quickstart.py` | `Model.add_string`, `Instance.solve`, status, values, objective | inline |
| `02_model_files.py` | load a `.mzn` file; output item via `str(solution)`; statistics | `aust_color.mzn` |
| `03_data_files.py` | one model with several `.dzn` files; `add_file` | `knapsack_unbounded.mzn`, `aust_colord.mzn` |
| `04_python_data.py` | parameters from Python: lists, 2-d arrays, strings, numpy | `simple-prod-planning.mzn` |
| `05_parameter_sweep.py` | many Instances from one Model; `UNSATISFIABLE` | `aust_colord.mzn` |
| `06_enums.py` | Python `Enum` as MiniZinc enum, in data and results | inline |
| `07_sets.py` | set parameters and `var set` results as Python sets | `setselect.mzn`, `teamselect.mzn` |
| `08_floats.py` | float variables; bounds Gecode needs; no trig without MPFR | `loan.mzn` |
| `09_all_solutions.py` | `all_solutions`, `nr_solutions`, `result[i, name]` | `queens.mzn`, `langford.mzn` |
| `10_intermediate_solutions.py` | every improving solution of an optimisation | `knapsack_unbounded.mzn` |
| `11_async_solutions.py` | `async for` over `solutions()`; stop early with `break` | `knapsack_unbounded.mzn` |
| `12_time_limits.py` | `time_limit`; `SATISFIED` vs `OPTIMAL_SOLUTION` vs `UNKNOWN` | `shipping.mzn`, `square_pack.mzn` |
| `13_solvers.py` | `Solver.lookup`, solver attributes, Gecode vs Chuffed, solver flags | `jobshop.mzn` |
| `14_concurrency.py` | `asyncio.gather` and threads; solves queue in one process | `knapsack_unbounded.mzn` |
| `15_branching.py` | `Instance.branch()` for what-if constraints | `photo.mzn` |
| `16_output_type.py` | a custom dataclass as the solution type | `nurses.mzn` |
| `17_model_interface.py` | `method`, `input`, `output` before data is given | `rcpsp.mzn` |
| `18_flatzinc.py` | `Instance.flat()` to compile to FlatZinc | `queens.mzn` |
| `19_command_line.py` | `minizinc.run`: CLI flags, model text, streamed output | `knapsack_unbounded.mzn`, inline |
| `20_errors.py` | `SyntaxError`, `TypeError`, `AssertionError`, warnings | `division.mzn`, `debug1.mzn`, inline |
| `21_dzn.py` | `parse_dzn`; `add_file(parse_data=True)` | `jobshop_data.dzn`, `knapsack1.dzn` |
| `22_check_solution.py` | `helpers.check_result` / `check_solution` with another solver | `stableroommates.mzn` |
| `23_solution_checker.py` | a `.mzc.mzn` checker and `solution.check()` | `knapsack_unbounded.mzn` |
| `24_search_annotations.py` | compare `int_search` strategies by node count | queens, inline |
| `25_scheduling.py` | RCPSP with named tasks from Python; text Gantt chart | `rcpsp.mzn` |
| `26_parallel_processes.py` | parallel solves with `ProcessPoolExecutor` | `square_pack.mzn` |

`Instance.diverse_solutions` is not shown. It needs the `mzn-analyse` executable, which pyminizinc does not ship.

## Models

The files in `models/` come from the [MiniZinc Handbook examples](https://github.com/MiniZinc/minizinc-examples) at commit `4eba8c7`, under the MIT license in `models/LICENSE`. They are unchanged, except:

- `knapsack_unbounded.mzn` is upstream `knapsack/knapsack.mzn`, renamed. The original name shadows the standard library's `knapsack.mzn` global, which MiniZinc warns about.

- `knapsack_unbounded.mzc.mzn` is new, written for `23_solution_checker.py`.

- `rcpsp_house.dzn` is left out. It declares variables, which MiniZinc 2.11 rejects in a data file. `25_scheduling.py` gives the same data from Python.
