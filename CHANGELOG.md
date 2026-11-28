# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The `.msc` executable paths are now computed from the wheel's install destinations, which `CMakeLists.txt` defines once. The hard-coded `../../../bin` failed only at solve time if a destination moved.

- Windows wheels are built with clang-cl. MSVC 19.52 miscompiles Gecode at `/O1` and `/O2`: satisfiable models report `UNSATISFIABLE`, and Gecode's own test suite fails and crashes. MSVC 19.44 builds it correctly, but pinning an older toolset ties the build to one runner image. Investigation: `docs/dev/windows-msvc.md`.

### Fixed

- The `dzn` extra failed to import on Python 3.15: `lark-parser` imports the removed `sre_parse` module. The extra now requires `lark>=1.1`, and `dzn.py` keeps lark 0.x parse trees with `maybe_placeholders=False`. Wheel tests now install the extra and numpy, so the DZN and numpy compat tests run in CI instead of skipping.

- On Windows, `Instance.solve()` raised a `DeprecationWarning` on Python 3.14, and would fail on 3.16. It set the asyncio event loop policy to Proactor, which has been the default since Python 3.8. The call is removed from the upstream `instance.py`.

- The recursion depth a model could reach depended on the calling thread's stack. On Windows, `python.exe`'s main thread stack made a 2000-deep recursion fail with "stack overflow". Each run now uses its own thread with a 64 MiB stack, so the depth limit is the same on every platform and thread.

- Linux builds failed to link `_core`. Gecode's static libraries were compiled without `-fPIC`, because libminizinc enables position-independent code only after Gecode's targets exist.

## [0.1.0]

### Added

- Chuffed 0.14.0 ships as a static `fzn-chuffed`, with its `.msc` and MiniZinc library, the same way as Gecode. It runs only as a child process: linking it into libminizinc would bring in process-global solver state and `exit()` on root failure. Its CMake does not work as a subproject, so it builds with `ExternalProject`.

- The public API is now minizinc-python's (`Model`, `Instance`, `Solver`, `Result`, `Status`, errors, `solve_async`, `solutions`, `analyse`, `flat`, helpers), on a new `InProcessDriver`. The upstream modules are adopted unchanged from commit `09b41f0`, and only the driver is replaced. The alternative, reimplementing the API, would drift from upstream. Upstream's test suite runs as `tests/compat`. Provenance and sync steps: `docs/dev/minizinc-python.md`. This replaces the earlier `solve()`/`solvers()`/`Result`/`Solution` API.

- `CancelToken` for `_core.run`. It stops compilation, through `Flattener::cancel`, and stops a running solver process, through libminizinc's own SIGTERM path. `terminate()` on the in-process process, and so breaking out of `solutions()`, now stops the run.

- Gecode is linked into libminizinc as well, through a CMake config shim. This enables solution checkers and the `-O3`+ presolver.

- libminizinc 2.11.0 is statically linked into `pyminizinc._core`, and its standard library ships in the wheel. `run(args, model)` gives the `minizinc` command line in-process. `solve()` returns a `Result` parsed from `--json-stream`, and `solvers()` lists solver configurations. In-process linking was chosen over the subprocess approach of minizinc-python so that no `minizinc` install is needed.

- Solver backends are not linked in. Linked backends would tie the wheel to host libraries. FlatZinc solvers are found through `.msc` files. MIP solvers load as plugins at first use.

- Gecode 6.6.0 ships in the wheel as a static `fzn-gecode`, with its `.msc` and MiniZinc library, and is the default solver. A child process was chosen over linking. libminizinc's linked Gecode is an internal presolver with four flags and no interrupt support. Linked Chuffed keeps process-global state and calls `exit()` on root failure. MPFR is left out to avoid an LGPL dependency, so float trig, exp and log constraints are rejected. An optional MPFR build is designed but deferred (`docs/dev/mpfr-gecode.md`).

- Initial project structure

- Core module with example functions

- Test suite with pytest

- Build system using scikit-build-core

### Changed

- Requires Python 3.12 or later. Every wheel is now the single stable-ABI (abi3) wheel, and the cp310 and cp311 jobs (10 of 15 wheel builds) are removed. Python 3.10 reached end of life in October 2026.

- Renamed the distribution and the package to `pyminizinc`. It no longer collides with minizinc-python's `minizinc` package, so both can be installed. Code and examples use `import pyminizinc as minizinc`, which keeps minizinc-python code unchanged apart from the import line.

- CI wheel builds run as one parallel job per platform and Python group, with native arm64 Linux runners instead of QEMU. Python 3.12+ shares one stable-ABI (abi3) wheel. Each build compiles the Python-independent libminizinc and Gecode, so serial per-version builds repeated that work. The duplicate `ci.yml` build matrix is removed; `build-publish.yml` now also runs on pushes to main.

### Fixed

- Importing the package set `MZN_STDLIB_DIR` for the whole process, so every `minizinc` subprocess used this package's stdlib, including minizinc-python's driver for another MiniZinc version. The stdlib is now set through a libminizinc override that does not reach child processes.

- Unbounded recursion in a model segfaulted the interpreter. The CLI catches this with a process-wide SIGSEGV handler that cannot be used in-process. A thread-local stack guard in libminizinc (`docs/dev/libminizinc-patches.md`) now raises a MiniZinc error instead.

- Ctrl-C during a solve on a non-main thread did nothing until the solver produced output. The signal reached libminizinc's handler on another thread while the run thread stayed blocked in `select()`. A per-run watcher now wakes it.

- The abi3 wheel shipped a version-specific `_core.cpython-3XX` extension. nanobind's `STABLE_ABI` needs `Development.SABIModule` from `find_package(Python)`, and silently falls back without it.

- `make build` passed `--reinstall-package minizinc`, but the distribution is `minizinc-py`. uv therefore reused a stale cached wheel.

