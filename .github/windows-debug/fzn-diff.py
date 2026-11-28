"""Diff two FlatZinc files, ignoring the order of each item's annotations."""

import difflib
import sys


def normalize(path: str) -> list[str]:
    lines = []
    with open(path) as f:
        for line in f:
            body, *anns = line.rstrip().removesuffix(";").split("::")
            lines.append("::".join([body, *sorted(anns)]) + ";\n")
    return lines


a, b = sys.argv[1:3]
diff = list(difflib.unified_diff(normalize(a), normalize(b), a, b))
sys.stdout.writelines(diff)
print("differ" if diff else "same")
sys.exit(1 if diff else 0)
