"""Use Python Enums as MiniZinc enums, for input data and in results."""

from enum import Enum

import pyminizinc as minizinc

Region = Enum("Region", ["WA", "NT", "SA", "Q", "NSW", "V", "T"])
Colour = Enum("Colour", ["red", "green", "blue"])

model = minizinc.Model()
model.add_string(
    """
    enum Region;
    enum Colour;
    array[int, 1..2] of Region: border;
    array[Region] of var Colour: colour;
    constraint forall(b in index_set_1of2(border))
                     (colour[border[b, 1]] != colour[border[b, 2]]);
    Colour: tasmania;
    constraint colour[T] = tasmania;
    """
)

# Assigning the Enum class defines the enum's members. The model refers to
# member T, so the enums must be set before the Instance analyses the model.
model["Region"] = Region
model["Colour"] = Colour

instance = minizinc.Instance(minizinc.Solver.lookup("gecode"), model)
R = Region
instance["border"] = [
    [R.WA, R.NT], [R.WA, R.SA], [R.NT, R.SA], [R.NT, R.Q], [R.SA, R.Q],
    [R.SA, R.NSW], [R.SA, R.V], [R.Q, R.NSW], [R.NSW, R.V],
]  # fmt: skip
# A single Enum member is an enum value.
instance["tasmania"] = Colour.red

result = instance.solve()
# Enum values come back as members of the Python Enum.
colour = dict(zip(Region, result["colour"], strict=True))
for region, c in colour.items():
    print(f"{region.name:>3}: {c.name}")

assert all(isinstance(c, Colour) for c in colour.values())
assert colour[R.T] is Colour.red
for a, b in instance["border"]:
    assert colour[a] != colour[b]
