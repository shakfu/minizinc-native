# TODO

## Critical

## High

- [ ] Windows: the MSVC build of Gecode reports satisfiable models as `UNSATISFIABLE`, in both `fzn-gecode` and the linked presolver/checker. Chuffed is unaffected. Wheels are disabled in `build-publish.yml` until fixed.

- [ ] Windows: the `.msc` executables end in `.exe`, which fails `tests/compat/test_solver.py` (`endswith("fzn-gecode")`). Drop `CMAKE_EXECUTABLE_SUFFIX` (MiniZinc appends `PATHEXT`) or adjust the test.

- [ ] Windows: wire `CancelToken` to libminizinc's console-control-event stop, so `terminate()` also stops a running solver.

- [ ] Offer the two libminizinc patches (`docs/dev/libminizinc-patches.md`) upstream.

- [ ] Propose `InProcessDriver` to minizinc-python as an optional backend, so `import minizinc` itself can use the in-process compiler.

- [ ] Test wheels on Windows and manylinux (cibuildwheel). Only macOS arm64 is verified. `OverflowHandler::install` differs on Windows.

- [ ] CI: cache compiler output (ccache, keyed on `thirdparty/` and the Gecode pin) so repeat PR builds skip libminizinc and Gecode.

- [ ] `Flattener::flatten` calls `exit(EXIT_FAILURE)` when `multiPassFlatten` returns null, ending the interpreter. Patch upstream to throw.

## Medium

- [ ] Upstream: `OverflowHandler::setEnv` dereferences null state unless `install()` ran. `_core.cpp` calls `install()` then restores the SIGSEGV handler; a null check upstream would remove that.

- [ ] Generate `_core.pyi` with `nanobind_add_stub` and drop the mypy override.

- [ ] Track minizinc-python releases; sync steps in `docs/dev/minizinc-python.md`.

## Low

- [ ] MPFR-enabled Gecode as `minizinc-native[mpfr]`, if users ask for it. Design: `docs/dev/mpfr-gecode.md`.

- [ ] Re-enable mimalloc with `MZN_MIMALLOC_OVERRIDE=OFF` if flattening speed matters. Check symbol clashes with CPython's bundled mimalloc first.
