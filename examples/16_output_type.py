"""Use your own dataclass as the solution type.

Model: nurses.mzn with nurses.dzn (MiniZinc Handbook).
"""

from dataclasses import dataclass
from pathlib import Path

import pyminizinc as minizinc

MODELS = Path(__file__).parent / "models"
DAY, NIGHT, OFF = 1, 2, 3


@dataclass(frozen=True)
class Roster:
    """Solution of nurses.mzn.

    The fields are the model's output variables. `_output_item` receives the
    text of the model's output item.
    """

    x: list[list[int]]
    _output_item: str = ""

    def on_shift(self, day: int, shift: int) -> int:
        return sum(row[day] == shift for row in self.x)

    def __str__(self) -> str:
        symbol = {DAY: "D", NIGHT: "N", OFF: "."}
        return "\n".join(
            f"nurse {n + 1}: " + " ".join(symbol[s] for s in row)
            for n, row in enumerate(self.x)
        )


model = minizinc.Model([MODELS / "nurses.mzn", MODELS / "nurses.dzn"])
# Set output_type on the model before creating the Instance.
model.output_type = Roster
result = minizinc.Instance(minizinc.Solver.lookup("gecode"), model).solve()

roster = result.solution
assert isinstance(roster, Roster)
print(roster)
for day in range(7):
    assert roster.on_shift(day, DAY) == 3  # o = 3 in nurses.dzn
    assert 2 <= roster.on_shift(day, NIGHT) <= 3  # l = 2, u = 3
