# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0]

### Added

- Chuffed 0.14.0 ships as a static `fzn-chuffed`, with its `.msc` and MiniZinc library, the same way as Gecode. It runs only as a child process: linking it into libminizinc would bring in process-global solver state and `exit()` on root failure. Its CMake does not work as a subproject, so it builds with `ExternalProject`.

- The public API is now minizinc-python's (`Model`, `Instance`, `Solver`, `Result`, `Status`, errors, `solve_async`, `solutions`, `analyse`, `flat`, helpers), on a new `InProcessDriver`. The upstream modules are adopted unchanged from commit `09b41f0`, and only the driver is replaced. The alternative, reimplementing the API, would drift from upstream. Upstream's test suite runs as `tests/compat`. Provenance and sync steps: `docs/dev/minizinc-python.md`.

- `CancelToken` for `_core.run`. It stops compilation, through `Flattener::cancel`, and stops a running solver process, through libminizinc's own SIGTERM path. `terminate()` on the in-process process, and so breaking out of `solutions()`, stops the run.

- Gecode is linked into libminizinc as well, through a CMake config shim. This enables solution checkers and the `-O3`+ presolver.

- libminizinc 2.11.0 is statically linked into `pyminizinc._core`, and its standard library ships in the wheel. `run(args, model)` gives the `minizinc` command line in-process. In-process linking was chosen over the subprocess approach of minizinc-python so that no `minizinc` install is needed.

- Solver backends are not linked in. Linked backends would tie the wheel to host libraries. FlatZinc solvers are found through `.msc` files. MIP solvers load as plugins at first use.

- Gecode 6.6.0 ships in the wheel as a static `fzn-gecode`, with its `.msc` and MiniZinc library, and is the default solver. A child process was chosen over linking. libminizinc's linked Gecode is an internal presolver with four flags and no interrupt support. Linked Chuffed keeps process-global state and calls `exit()` on root failure. MPFR is left out to avoid an LGPL dependency, so float trig, exp and log constraints are rejected. An optional MPFR build is designed but deferred (`docs/dev/mpfr-gecode.md`).

- The bundled standard library is set through a libminizinc override, not `MZN_STDLIB_DIR`. The variable would reach every `minizinc` subprocess, including minizinc-python's driver for another MiniZinc version.

- Deep or unbounded recursion in a model raises a MiniZinc "stack overflow" error instead of crashing the interpreter. The CLI's process-wide SIGSEGV handler cannot be used in-process, so a thread-local stack guard in libminizinc checks the depth (`docs/dev/libminizinc-patches.md`). Each run uses its own thread with a 64 MiB stack, so the limit does not depend on the calling thread.

- Ctrl-C stops a solve running on any thread. A per-run watcher wakes the run thread, which libminizinc otherwise leaves blocked in `select()` until the solver writes output.

- The `dzn` extra requires `lark>=1.1`, not minizinc-python's `lark-parser`, which fails to import on Python 3.15 (`sre_parse` was removed). `dzn.py` builds its parser with `maybe_placeholders=False` to keep lark 0.x parse trees.

- `Instance.solve()` does not set the asyncio event loop policy on Windows, unlike minizinc-python. Proactor has been the default since Python 3.8, and the call warns on Python 3.14 and fails on 3.16.

- Requires Python 3.12 or later. Every wheel is the single stable-ABI (abi3) wheel. Python 3.10 reached end of life in October 2026.

- Windows wheels are built with clang-cl. MSVC 19.52 miscompiles Gecode at `/O1` and `/O2`: satisfiable models report `UNSATISFIABLE`, and Gecode's own test suite fails and crashes. MSVC 19.44 builds it correctly, but pinning an older toolset ties the build to one runner image. Investigation: `docs/dev/windows-msvc.md`.
