# TODO

## Critical

## High

- [ ] Windows: wire `CancelToken` to libminizinc's console-control-event stop, so `terminate()` also stops a running solver.

- [ ] Offer the two libminizinc patches (`docs/dev/libminizinc-patches.md`) upstream.

- [ ] Propose `InProcessDriver` to minizinc-python as an optional backend, so `import minizinc` itself can use the in-process compiler.

- [ ] CI: cache compiler output (ccache, keyed on `thirdparty/` and the Gecode pin) so repeat PR builds skip libminizinc and Gecode.

- [ ] `Flattener::flatten` calls `exit(EXIT_FAILURE)` when `multiPassFlatten` returns null, ending the interpreter. Patch upstream to throw.

## Medium

- [ ] Upstream: `OverflowHandler::setEnv` dereferences null state unless `install()` ran. `_core.cpp` calls `install()` then restores the SIGSEGV handler; a null check upstream would remove that.

- [ ] Upstream: `Instance.flat()` always yields empty statistics. The driver passes `--json-stream`, so statistics arrive as JSON objects, but `flat()` matches the text form `%%%mzn-stat: k=v`. minizinc-python with an external `minizinc` gives `{}` too. Report upstream, or patch `instance.py` (which is byte-identical to upstream now).

- [ ] Track minizinc-python releases; sync steps in `docs/dev/minizinc-python.md`.

## Low

- [ ] MPFR-enabled Gecode as `pyminizinc[mpfr]`, if users ask for it. Design: `docs/dev/mpfr-gecode.md`.

- [ ] Re-enable mimalloc with `MZN_MIMALLOC_OVERRIDE=OFF` if flattening speed matters. Check symbol clashes with CPython's bundled mimalloc first.
