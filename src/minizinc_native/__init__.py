#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
"""MiniZinc for Python, with the compiler linked in-process.

The API is minizinc-python's (``Model``, ``Instance``, ``Solver``, ...).
``default_driver`` runs libminizinc in this process; no ``minizinc``
executable is needed. Modified from minizinc-python's ``__init__.py``; see
docs/dev/minizinc-python.md.
"""

import logging
from pathlib import Path

from minizinc_native import _core as _core  # explicit re-export for mypy

#: Standard library shipped with this package. It sits next to the extension,
#: which in an editable install is not next to this file.
STDLIB_DIR = Path(_core.__file__).parent / "share" / "minizinc"

# libminizinc looks for its stdlib next to the executable, which here is the
# Python binary. MZN_STDLIB_DIR still takes precedence. Setting that variable
# instead would leak into minizinc subprocesses, e.g. minizinc-python's.
_core.set_stdlib_dir(str(STDLIB_DIR))

from ._core import MZN_VERSION, run
from ._inprocess import InProcessDriver
from .driver import Driver
from .error import ConfigurationError, MiniZincError
from .instance import Instance
from .model import Method, Model
from .result import Result, Status
from .solver import Solver
from .types import AnonEnum, ConstrEnum

__version__ = "0.1.0"

logger = logging.getLogger("minizinc")

#: Default MiniZinc driver used by the python package. ``Driver.find()``
#: still returns a driver for an external ``minizinc`` executable.
default_driver: Driver | None = InProcessDriver()

__all__ = [
    "MZN_VERSION",
    "STDLIB_DIR",
    "AnonEnum",
    "ConfigurationError",
    "ConstrEnum",
    "Driver",
    "InProcessDriver",
    "Instance",
    "Method",
    "MiniZincError",
    "Model",
    "Result",
    "Solver",
    "Status",
    "__version__",
    "default_driver",
    "run",
]
