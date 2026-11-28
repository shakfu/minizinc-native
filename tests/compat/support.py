#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.

import unittest
from typing import ClassVar

import pytest

from minizinc_native import Instance, Solver

# minizinc-native: upstream assumes the full MiniZinc bundle; only Gecode ships here.
def requires_solver(tag):
    try:
        Solver.lookup(tag)
        return pytest.mark.skipif(False, reason="")
    except LookupError:
        return pytest.mark.skip(reason=f"solver {tag} not installed")


class InstanceTestCase(unittest.TestCase):
    code = ""
    instance: Instance
    solver: ClassVar[Solver]

    @classmethod
    def setUpClass(cls):
        cls.solver = Solver.lookup("gecode")

    def setUp(self):
        self.instance = Instance(self.solver)
        self.instance.add_string(self.code)
