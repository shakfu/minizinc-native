# Gecode and MSVC 19.5x

Windows wheels build with clang-cl (`CIBW_ENVIRONMENT_WINDOWS` in `build-publish.yml`). MSVC 19.52 produces a Gecode that reports satisfiable models as `UNSATISFIABLE`.

Diagnostic workflow: `.github/workflows/windows-debug.yml` (manual dispatch). It builds upstream Gecode 6.6.0 alone, with no project code, and runs Gecode's own test suite (`gecode-test -tag check`, 518 tests) plus two fixtures solved on macOS.

## Results (2026-11-28)

| Compiler | Flags | Gecode tests | Fixtures |
|-|-|-|-|
| MSVC 19.52.37029 (VS 18 2026, `windows-latest`) | `/O2` | ~312 fail, then segfault | `UNSATISFIABLE` |
| MSVC 19.52.37029 | `/O1` | ~317 fail, then segfault | `UNSATISFIABLE` |
| MSVC 19.52.37029 | `/Od` | 518 pass | ok |
| MSVC 19.44.35230 (`windows-2022`) | `/O2` | 518 pass | ok |
| clang-cl 22.1.3 (`-T ClangCL`) | `/O2` | 518 pass | ok |

Runs: 46118687236, 46121382218, 46125297427. Failures concentrate in `Int::Linear::Bool` (121), `ArgMax`, `ArgMaxBool`, `MinDistance`, `Cumulative::Man`, `BoolExpr` (24 each) and `Abs` (18). Smallest reproducer: `gecode-test -test Int::Arithmetic::ArgMax::0::-::1 -replay 1914720637 -fixprob 1`.

The 19.44 pass makes a 19.5x optimizer regression the likely cause. Undefined behaviour in Gecode that only 19.5x exploits is not ruled out. Neither the MSVC nor the Gecode issue tracker has been checked.

## Package

With clang-cl the whole package (libminizinc, Gecode, Chuffed via `ExternalProject`, `_core`) builds with Clang. Run 46131967711: `pytest tests` 76 passed, 20 skipped. The MSVC 19.52 package build fails 17 tests, all wrong answers.
