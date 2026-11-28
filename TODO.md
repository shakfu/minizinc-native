# TODO

## Critical

## High

- [ ] Windows: wire `CancelToken` to libminizinc's console-control-event stop, so `terminate()` also stops a running solver.

- [ ] Offer the two libminizinc patches (`docs/dev/libminizinc-patches.md`) upstream.

- [ ] Propose `InProcessDriver` to minizinc-python as an optional backend, so `import minizinc` itself can use the in-process compiler.

- [ ] Test wheels on Windows and manylinux (cibuildwheel). Only macOS arm64 is verified. `OverflowHandler::install` differs on Windows.

- [ ] CI: cache compiler output (ccache, keyed on `thirdparty/` and the Gecode pin) so repeat PR builds skip libminizinc and Gecode. Python 3.10 is past end of life (October 2026); dropping it removes 5 of the 15 wheel jobs.

- [ ] `Flattener::flatten` calls `exit(EXIT_FAILURE)` when `multiPassFlatten` returns null, ending the interpreter. Patch upstream to throw.

## Medium

- [ ] Upstream: `OverflowHandler::setEnv` dereferences null state unless `install()` ran. `_core.cpp` calls `install()` then restores the SIGSEGV handler; a null check upstream would remove that.

- [ ] Generate `_core.pyi` with `nanobind_add_stub` and drop the mypy override.

- [ ] Track minizinc-python releases; sync steps in `docs/dev/minizinc-python.md`.

## Low

- [ ] MPFR-enabled Gecode as `minizinc-native[mpfr]`, if users ask for it. Design: `docs/dev/mpfr-gecode.md`.

- [ ] Re-enable mimalloc with `MZN_MIMALLOC_OVERRIDE=OFF` if flattening speed matters. Check symbol clashes with CPython's bundled mimalloc first.
