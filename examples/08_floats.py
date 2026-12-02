"""Float parameters and variables, and the bundled Gecode's float limits.

Model: loan.mzn with loan1.dzn and loan2.dzn (MiniZinc Handbook).
"""

from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
gecode = minizinc.Solver.lookup("gecode")

# loan1.dzn fixes principal P, rate I and repayment R: compute what is owed.
result = minizinc.Instance(
    gecode, minizinc.Model([MODELS / "loan.mzn", MODELS / "loan1.dzn"])
).solve()
print(result.solution)
assert abs(result["B4"] - 65.78) < 0.01

# loan2.dzn fixes P, I and B4 = 0: compute the repayment. Gecode rejects
# unbounded float variables in linear constraints, so bound them first.
model = minizinc.Model([MODELS / "loan.mzn", MODELS / "loan2.dzn"])
model.add_string(
    "constraint R in 0.0..10000.0;\n"
    "constraint forall(b in [B1, B2, B3, B4])(b in -1.0e6..1.0e6);\n"
)
result = minizinc.Instance(gecode, model).solve()
print(result.solution)
assert abs(result["R"] - 275.49) < 0.01

# The bundled Gecode is built without MPFR, so float trigonometric, exp and
# log constraints are rejected.
model = minizinc.Model()
model.add_string("var 0.0..3.0: x; constraint sin(x) > 0.5; solve satisfy;")
try:
    minizinc.Instance(gecode, model).solve()
except minizinc.MiniZincError as err:
    print("sin(x) rejected:", err)
else:
    raise SystemExit("expected sin(x) to be rejected")
