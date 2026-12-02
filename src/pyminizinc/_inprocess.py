"""`Driver` that runs libminizinc in this process instead of a ``minizinc`` program.

The upstream `Instance` and `Model` code reaches MiniZinc only through
`Driver._run` and `Driver._create_process`. This module provides both, so the
upstream modules run unchanged. See docs/dev/minizinc-python.md.
"""

from __future__ import annotations

import asyncio
import atexit
import logging
import os
import subprocess
import threading
import weakref
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pyminizinc import _core
from pyminizinc.driver import Driver
from pyminizinc.error import parse_error
from pyminizinc.json import decode_json_stream

if TYPE_CHECKING:
    from pyminizinc.solver import Solver

logger = logging.getLogger("minizinc")

# Runs whose threads are still alive, cancelled at interpreter exit.
_live: weakref.WeakSet[_InProcessProcess] = weakref.WeakSet()


class InProcessDriver(Driver):
    """Runs the MiniZinc driver code linked into `pyminizinc._core`.

    `executable` is the path of that extension module. Runs are serialised:
    concurrent solves queue rather than run in parallel.
    """

    def __init__(self) -> None:
        self._executable = Path(_core.__file__)

    @property
    def minizinc_version(self) -> str:
        return str(_core.run(["--version"])[1])

    @staticmethod
    def _command(args: list[Any], solver: str | None) -> list[str]:
        # Upstream appends to the caller's list too.
        args.append("--json-stream")
        cmd = [] if solver is None else ["--solver", solver]
        cmd.append("--allow-multiple-assignments")
        cmd += [str(a) for a in args]
        logger.debug(f'InProcessDriver -> command: "{" ".join(cmd)}"')
        return cmd

    def _run(
        self, args: list[Any], solver: Solver | None = None
    ) -> subprocess.CompletedProcess[bytes]:
        if solver is None:
            cmd = self._command(args, None)
            code, out, err = _core.run(cmd)
        else:
            with solver.configuration() as conf:
                cmd = self._command(args, conf)
                code, out, err = _core.run(cmd)
        output = subprocess.CompletedProcess(cmd, code, out.encode(), err.encode())
        if code != 0:
            # The error is usually reported in the JSON stream.
            for _ in decode_json_stream(output.stdout):
                pass
            raise parse_error(output.stderr)
        return output

    async def _create_process(  # type: ignore[override]  # ty: ignore[incompatible-method-override]
        self, args: list[Any], solver: str | None = None
    ) -> _InProcessProcess:
        return _InProcessProcess(self._command(args, solver))


class _InProcessProcess:
    """Stands in for the `asyncio.subprocess.Process` upstream expects.

    The run happens on a worker thread and feeds `stdout` and `stderr`.
    `terminate` and `kill` cancel it: a running solver process is stopped,
    and compilation in progress finishes first.
    """

    def __init__(self, cmd: list[str]) -> None:
        self._loop = asyncio.get_running_loop()
        self.stdout = asyncio.StreamReader()
        self.stderr = asyncio.StreamReader()
        self.pid = os.getpid()
        self.returncode: int | None = None
        self._token = _core.CancelToken()
        self._done: asyncio.Future[int] = self._loop.create_future()
        self._thread = threading.Thread(
            target=self._work, args=(cmd,), name="minizinc-run", daemon=True
        )
        _live.add(self)
        self._thread.start()

    def _post(self, fn: Callable[..., object], *args: object) -> None:
        try:
            self._loop.call_soon_threadsafe(fn, *args)
        except RuntimeError:  # loop closed: nobody reads the output any more
            self._token.cancel()

    def _work(self, cmd: list[str]) -> None:
        code: int | None = None
        error: BaseException | None = None
        try:
            code = _core.run(
                cmd,
                on_stdout=lambda s: self._post(self.stdout.feed_data, s.encode()),
                on_stderr=lambda s: self._post(self.stderr.feed_data, s.encode()),
                cancel=self._token,
            )[0]
        except BaseException as e:  # noqa: BLE001 -- forwarded to wait(), incl. KeyboardInterrupt
            error = e
        self._post(self._finish, code, error)

    def _finish(self, code: int | None, error: BaseException | None) -> None:
        self.stdout.feed_eof()
        self.stderr.feed_eof()
        _live.discard(self)
        if error is not None:
            self.returncode = 1
            self._done.set_exception(error)
        else:
            self.returncode = code
            self._done.set_result(code if code is not None else 1)

    async def wait(self) -> int:
        return await asyncio.shield(self._done)

    def terminate(self) -> None:
        self._token.cancel()

    kill = terminate


@atexit.register
def _cancel_live_runs() -> None:
    runs = list(_live)
    for p in runs:
        p.terminate()
    for p in runs:
        p._thread.join(timeout=5)
