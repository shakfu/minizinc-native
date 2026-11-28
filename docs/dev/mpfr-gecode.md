# MPFR-enabled Gecode as an optional install

Status: deferred. Build it if users ask for transcendental float constraints.

## Problem

The bundled `fzn-gecode` is built with `GECODE_ENABLE_MPFR=OFF`. Gecode then has no propagators for float `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `exp`, `ln` and `log10` (each checked). A model that uses them raises:

```
MiniZincError: Error: Registry: Constraint float_sin not found
```

Linear and polynomial float constraints, `sqrt`, and `pow` with an integer exponent still work. `pow` with a non-integer exponent fails with a different error ("integer exponent or a fixed positive base"). It is unverified whether MPFR changes that.

MPFR is off for two reasons:

- MPFR (LGPLv3+) and GMP (LGPLv3 or GPLv2) would add LGPL obligations to the wheel.
- GMP builds with autotools, needs assembly per architecture, and builds on Windows only with MinGW.

Homebrew's Gecode 6.6.0 is also built without MPFR: `libgecodefloat.dylib` links neither library. Users who install MiniZinc through Homebrew already work without these constraints.

## Why not an extra on `minizinc-native`

An extra (`minizinc-native[mpfr]`) can only add dependencies. It cannot change how the installed wheel was compiled. The MPFR build must ship as a separate distribution.

## Design

1. **Distribution `minizinc-native-mpfr`.** It contains no Python extension, only:
   - `fzn-gecode`, built with `GECODE_ENABLE_MPFR=ON`;
   - `libgmp` and `libmpfr` as shared libraries;
   - `share/minizinc/solvers/gecode.msc` and `share/minizinc/gecode/`.

   It is one `py3-none-<platform>` wheel per platform, not one per Python version.

2. **Extra on the base package.**

   ```toml
   [project.optional-dependencies]
   mpfr = ["minizinc-native-mpfr==<same version>"]
   ```

3. **Selection.** If `minizinc_native_mpfr` is importable, `minizinc_native/__init__.py` prepends its solvers directory to `MZN_SOLVER_PATH`. `SolverConfigs` searches `MZN_SOLVER_PATH` before `<stdlib>/solvers` (`lib/solver_config.cpp`). On equal id and version it takes the first config found, so the MPFR build replaces the bundled one. No other base-package change is needed.

4. **Licence.** The base stays `MIT AND MPL-2.0`. The companion is `MIT AND LGPL-3.0-or-later`. It must:
   - ship the LGPLv3 and GPLv3 texts;
   - make the exact GMP and MPFR sources available, e.g. in its sdist or a GitHub release;
   - keep the libraries replaceable, which shared linking does.

   See LGPLv3 section 4: <https://www.gnu.org/licenses/lgpl-3.0.html>.

## Costs

- A second release pipeline. The versions of the two packages must move together.
- GMP and MPFR builds per platform: Linux x86_64 and aarch64, macOS arm64 and x86_64.
- Windows: GMP needs MinGW, while Gecode and libminizinc build with MSVC. Either solve that or mark the extra `sys_platform != "win32"`.
- Wheel repair (`delocate`, `auditwheel`) must handle an executable that links shared libraries. It handles extension modules by default. Verify this before release.

## Alternative without a release

A user can point `MZN_SOLVER_PATH` at any MPFR-enabled Gecode `.msc`. That Gecode then wins over the bundled one for the reason in step 3. This costs nothing, but few users have such a build.

## Trigger

Implement when issues or requests show that users need transcendental float constraints with Gecode. Until then, the README documents the limitation.
