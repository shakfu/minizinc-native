# minizinc-python API on an in-process driver

pyminizinc reuses minizinc-python's modules and replaces only how they reach MiniZinc. The package is `pyminizinc`, so it can sit next to minizinc-python's `minizinc`. Code and examples import it as `import pyminizinc as minizinc`.

## Provenance

- Source: <https://github.com/MiniZinc/minizinc-python>, commit `09b41f030e6a58acf0358a2cfe398a83ebce8539` (develop, 2026-09-10, version 0.10.0).
- Licence: MPL-2.0 (`thirdparty/minizinc-python/LICENSE`). Each file keeps its MPL header.

| Path | State |
|-|-|
| `src/pyminizinc/{analyse,driver,dzn,error,helpers,instance,json,model,pygments,result,solver,types}.py` | Upstream with absolute imports rewritten (5 lines, see Syncing). Excluded from ruff; mypy does not report their errors. |
| `src/pyminizinc/{dzn,instance}.py` | As above, plus one patch each (below). |
| `src/pyminizinc/__init__.py` | Modified (below). |
| `src/pyminizinc/_inprocess.py` | New: `InProcessDriver`. |
| `tests/compat/` | Upstream `tests/`, with the same import rewrite and skips for solvers that are not bundled. |

Changes to `__init__.py`:

- `default_driver` is an `InProcessDriver`. `Driver.find()` and `Driver(path)` still give a driver for an external `minizinc` executable.
- New exports: `InProcessDriver`, `MZN_VERSION`, `STDLIB_DIR`, `run`.
- `"Diversity"` is removed from `__all__`. Upstream lists it but never defines it, so `from minizinc import *` raises `AttributeError` there.
- `__version__` is this package's version.
- The bundled stdlib is registered with `_core.set_stdlib_dir`. It is not set through `MZN_STDLIB_DIR`, which would leak into upstream's subprocess driver.
- The logger keeps upstream's name, `"minizinc"`, so existing logging configuration applies.

Patch to `instance.py`: `Instance.solve()` no longer calls `asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())` on Windows. Proactor has been the Windows default since Python 3.8. Python 3.14 deprecates the call and 3.16 removes it; the extra `DeprecationWarning` failed two `tests/compat` warning-count tests. Not yet offered upstream.

Patch to `dzn.py`: the parser is built with `maybe_placeholders=False`. The `dzn` extra requires `lark>=1.1` instead of upstream's `lark-parser`, which imports `sre_parse` and so fails on Python 3.15. Lark 1.0 changed the `maybe_placeholders` default to `True`, which fills empty `[...]` optionals in the grammar with `None`. Not yet offered upstream.

Changes to `tests/compat/`: `support.py` adds `requires_solver`, applied to the Chuffed and COIN-BC tests in `test_solver.py` and `test_helpers.py`. Gecode and Chuffed are bundled, so only the COIN-BC test skips.

## Why a driver, not a rewrite

Upstream's `Instance` reaches MiniZinc through exactly two `Driver` methods:

- `_run(args, solver)`: a blocking run that returns a `CompletedProcess`. It is used for analysis, `flat()` and `--solvers-json`.
- `_create_process(args, solver)`: returns an `asyncio.subprocess.Process`. Its `stdout` streams `--json-stream` messages, and `terminate()` stops it.

`InProcessDriver` implements both on `pyminizinc._core.run`, so all upstream behaviour comes from upstream code.

## The process stand-in

`_create_process` returns `_InProcessProcess`:

- `_core.run` runs on a daemon thread. Output lines are fed to `asyncio.StreamReader`s with `call_soon_threadsafe`.
- `wait()` returns the exit code. An exception from the run, including `KeyboardInterrupt`, is raised from `wait()`.
- `terminate()` and `kill()` call `CancelToken.cancel()`.
- If the event loop closes first, the run is cancelled. At interpreter exit, live runs are cancelled and joined.

## Cancellation and signals (`_core.cpp`)

Each run starts a watcher thread that polls every 20 ms.

- **Cancel during compilation:** the watcher calls `Flattener::cancel()`. libminizinc's own `--time-limit` thread does the same. Compilation throws `Timeout` at its next step.
- **Cancel during a solver process:** libminizinc installs its SIGINT/SIGTERM handler only while a solver process runs. The watcher sees the handler is installed, sets the protected `Process<S2O>::hadTerm` flags through a subclass, and sends the run thread a no-op `SIGURG`. That interrupts `select()`, and libminizinc stops the child as it would on SIGTERM.
- **Ctrl-C on another thread:** a process-directed SIGINT reaches libminizinc's handler, but `select()` keeps blocking on the run thread. The watcher sees `hadInterrupt` and sends the same wake-up signal. During compilation, asyncio's SIGINT handler cancels the task instead, and upstream then calls `terminate()`.
- A cancelled run returns `CANCELLED` (-15), as asyncio reports a process ended by SIGTERM.
- An external SIGTERM caught by libminizinc is re-raised after the run, as the `minizinc` executable does.
- Windows: only compilation can be cancelled. libminizinc stops Windows solver processes with console control events, which are not wired up.

## Remaining differences from upstream with a subprocess

- **Serialised runs.** One run at a time per process, because libminizinc has process-wide state: signal handlers, the solver registry, `Process` statics. `asyncio.gather` over several instances gives correct results, one after another.
- **Crash isolation.** A crash in libminizinc ends the interpreter. Remaining known case: `Flattener::flatten` calls `exit()` when `multiPassFlatten` returns null. Solvers still run as child processes.
- **In-process MIP plugins** (HiGHS, CPLEX, ...) are not interruptible. They do not run through `Process`.
- **`executable`** is the path of the extension module.

## Syncing with upstream

1. Download the new commit. Copy the 12 upstream modules into `src/pyminizinc/` and `tests/` into `tests/compat/`.
2. Rewrite the absolute imports:

   ```sh
   sed -i '' -E 's/^([[:space:]]*)import minizinc$/\1import pyminizinc as minizinc/;
                 s/^([[:space:]]*)from minizinc([ .])/\1from pyminizinc\2/' \
       src/pyminizinc/{analyse,driver,dzn,error,helpers,instance,json,model,pygments,result,solver,types}.py \
       tests/compat/*.py
   ```

   A bare submodule import such as `import minizinc.instance` needs a manual change to `import pyminizinc.instance`. At `09b41f0` there is one, in `test_errors.py`.
3. Re-apply the `__init__.py` changes, the `dzn.py` and `instance.py` patches and the `tests/compat` skips listed above.
4. Check `Driver._run` and `_create_process` for signature or behaviour changes. `_inprocess.py` mirrors them.
5. Run `make qa`. `tests/compat` is the compatibility check.
