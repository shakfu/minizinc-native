"""Handle compile errors, evaluation errors and MiniZinc warnings.

Models: division.mzn and debug1.mzn (MiniZinc Handbook, buggy/).
"""

import warnings
from pathlib import Path

import pyminizinc as minizinc
from pyminizinc.error import AssertionError as MznAssertionError
from pyminizinc.error import EvaluationError
from pyminizinc.error import SyntaxError as MznSyntaxError
from pyminizinc.error import TypeError as MznTypeError

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")


def solve(source: str) -> minizinc.Result:
    model = minizinc.Model()
    model.add_string(source)
    return minizinc.Instance(gecode, model).solve()


# Every error is a MiniZincError. Compile errors are raised when the Instance
# is created, since that analyses the model; others when solving.
cases = {
    MznSyntaxError: "var int: x; constraint x > ;",
    MznTypeError: 'var int: x; constraint x = "a";',
    minizinc.MiniZincError: "int: y = [1, 2][3]; var 0..y: x;",
}
for kind, source in cases.items():
    try:
        solve(source)
    except kind as err:
        loc = err.location
        print(f"{type(err).__name__}: {err} (line {loc.lines[0]}, cols {loc.columns})")
    else:
        raise SystemExit(f"expected {kind.__name__}")

# assert() in a model raises AssertionError, a kind of EvaluationError.
try:
    minizinc.Instance(gecode, minizinc.Model(MODELS / "division.mzn")).solve()
except MznAssertionError as err:
    assert isinstance(err, EvaluationError)
    print("AssertionError:", err)

# Some faults only warn. debug1.mzn reads b[0]: the constraint becomes
# false, and the model has no solution. Warnings use the warnings module.
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    result = minizinc.Instance(gecode, minizinc.Model(MODELS / "debug1.mzn")).solve()
for w in caught:
    print(f"{w.category.__name__}: {str(w.message).splitlines()[0]}")
assert result.status == minizinc.Status.UNSATISFIABLE
assert any(issubclass(w.category, minizinc.error.MiniZincWarning) for w in caught)
