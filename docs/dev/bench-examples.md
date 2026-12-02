# Example benchmark

`make bench-examples` runs `scripts/bench_examples.py`. It times each script in `examples/` under pyminizinc and under minizinc-python 0.10, which runs the `minizinc` executable on `PATH` as a subprocess. The script installs minizinc-python into a temporary venv with uv and rewrites each example's import. An example that fails under minizinc-python is reported as n/a.

Each figure is a whole script run, from interpreter start to exit. Bare Python start-up is 13 ms.

## Results, 2026-12-02

Apple Silicon Mac, MiniZinc 2.11.0 from Homebrew.

| | pyminizinc | minizinc-python |
|-|-|-|
| package | 0.1.0 | 0.10.0 |
| MiniZinc | 2.11.0 (in-process) | 2.11.0 (`minizinc` subprocess) |
| Gecode | 6.6.0 (bundled) | 6.6.1 |

Python 3.14.7, macOS-26.7.3-arm64-arm-64bit-Mach-O.
Median wall time of 5 runs after 1 warmup.

| example | pyminizinc (s) | minizinc-python (s) | ratio |
|-|-:|-:|-:|
| import | 0.082 | 0.135 | 1.65 |
| 01_quickstart | 0.550 | 0.755 | 1.37 |
| 02_model_files | 0.547 | 0.764 | 1.40 |
| 03_data_files | 1.058 | 1.625 | 1.54 |
| 04_python_data | 0.744 | 1.031 | 1.39 |
| 05_parameter_sweep | 0.889 | 1.278 | 1.44 |
| 06_enums | 0.557 | 0.775 | 1.39 |
| 07_sets | 0.906 | 1.219 | 1.34 |
| 08_floats | 0.881 | 1.306 | 1.48 |
| 09_all_solutions | 0.900 | 1.315 | 1.46 |
| 10_intermediate_solutions | 0.541 | 0.763 | 1.41 |
| 11_async_solutions | 0.635 | 0.902 | 1.42 |
| 12_time_limits | 1.758 | 2.173 | 1.24 |
| 13_solvers | 1.072 | 1.544 | 1.44 |
| 14_concurrency | 1.384 | 1.326 | 0.96 |
| 15_branching | 1.013 | 1.476 | 1.46 |
| 16_output_type | 0.564 | 0.761 | 1.35 |
| 17_model_interface | 0.470 | 0.599 | 1.27 |
| 18_flatzinc | 0.559 | 0.759 | 1.36 |
| 19_command_line | | n/a: AttributeError: module 'minizinc' has no attribute 'MZN_VERSION' | |
| 20_errors | 0.900 | 1.378 | 1.53 |
| 21_dzn | 0.581 | 0.789 | 1.36 |
| 22_check_solution | 0.876 | 1.247 | 1.42 |
| 23_solution_checker | 1.560 | 1.894 | 1.21 |
| 24_search_annotations | 1.056 | 1.488 | 1.41 |
| 25_scheduling | 0.563 | 0.770 | 1.37 |
| 26_parallel_processes | 0.953 | 1.401 | 1.47 |
| **total** | **21.52** | **29.34** | **1.36** |

## Reading the results

- Every `minizinc` call from minizinc-python starts a process. `minizinc --version` alone takes 53 ms as a subprocess. A separate measurement timed calls on a trivial model: `Instance.analyse()` took 75 ms in-process and 117 ms as a subprocess, and `solve()` took 89 ms and 155 ms.

- Ratios are highest for scripts that make many calls: 03 creates 4 Instances and gets 1.54. They are lowest where solver time dominates: 12 waits on two 0.5 s time limits and gets 1.24.

- `14_concurrency` is slower, at 0.96. Its 3 solves run in parallel as minizinc-python subprocesses. pyminizinc runs one solve at a time per process.

- The import is 53 ms slower for minizinc-python. Its `__init__` calls `Driver.find()`, which checks the version by running `minizinc --version`.

## Caveats

- The two sides run different Gecode builds: bundled 6.6.0 (static, no MPFR) against Homebrew's 6.6.1. Solver time is part of each figure.

- Chuffed is the same binary on both sides. The script points `MZN_SOLVER_PATH` at pyminizinc's bundled Chuffed, since Homebrew ships none.

- The results come from one machine and one run of 5 timings per script. Linux and Windows were not measured. Spawning a process costs more on Windows, so the gap may differ there.

- The examples are small. In a long solve, process start-up is a negligible share, and both packages run the same solver.
