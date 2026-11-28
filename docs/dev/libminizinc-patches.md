# Local changes to libminizinc

`thirdparty/libminizinc` is libminizinc 2.11.0 with the patch `thirdparty/patches/libminizinc-embedding.patch` applied. The three changes do nothing unless an embedder uses them, so the `minizinc` executable behaves as before. All are candidates for upstream.

## Stack guard

`MiniZinc::stack_limit` (thread-local, default 0) is checked in `CallStackItem`'s constructor, next to `checkCancel()`. Below the limit, flattening throws `Error("stack overflow: ...")`.

The CLI detects stack overflow with a process-wide SIGSEGV handler on an alternate stack (`OverflowHandler`), and then calls `_exit(1)`. An embedder can use neither. Without the guard, a model with unbounded recursion segfaults the Python interpreter. Upstream's `test_infinite_recursion` does this.

`_core.cpp` sets the limit per run. It uses the calling thread's stack bounds plus a 256 KiB margin for the frames between checks.

## `MznSolver::flattener()`

This is a public accessor for the private `_flt`. `_core.cpp` uses it to call `Flattener::cancel()` from its watcher thread, which stops compilation. libminizinc's own time-limit thread makes the same call.

## `FileUtils::set_share_directory()`

`share_directory()` returns this directory unless `MZN_STDLIB_DIR` is set. Without the override it searches upwards from the executable, which here is the Python binary.

libminizinc reads the stdlib location in the `MznSolver` constructor, before it parses any arguments. So `--stdlib-dir` comes too late for paths that solver configs add, such as HiGHS's `-Glinear`. Setting `MZN_STDLIB_DIR` from Python also worked, but every `minizinc` subprocess in the process inherited it, including minizinc-python's driver for a different MiniZinc version.

## Build-side changes (no source patch)

- `cmake/gecode-shim/GecodeConfig.cmake` satisfies libminizinc's `find_package(Gecode CONFIG)` with the in-tree Gecode build. Linking Gecode enables solution checkers (`.mzc.mzn`) and the `-O3`+ presolver.
- Two settings in the top-level `CMakeLists.txt` make libminizinc's own export of `mzn` work:
  - `GECODE_INSTALL=ON`. Its install rules are outside the `python` component, so they do not reach the wheel.
  - `export(EXPORT GecodeTargets)`.

## Re-applying after a libminizinc update

```sh
cd thirdparty/libminizinc && patch -p1 < ../patches/libminizinc-embedding.patch
```

If a hunk fails, re-create the changes by hand and regenerate the patch with `diff -u`.
