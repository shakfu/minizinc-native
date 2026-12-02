"""In-process MiniZinc driver."""

from collections.abc import Callable, Sequence


MZN_VERSION: str = '2.11.0'

CANCELLED: int = -15

class CancelToken:
    """Requests that a running `run` stop."""

    def __init__(self) -> None: ...

    def cancel(self) -> None:
        """
        Stop the run: compilation stops at its next step and a solver
        process is terminated (POSIX only).
        """

    @property
    def cancelled(self) -> bool: ...

def set_stdlib_dir(dir: str) -> None:
    """
    Use `dir` as the standard library (and its solvers/) unless
    MZN_STDLIB_DIR is set. Unlike that variable, it does not reach
    child processes.
    """

def run(args: Sequence[str], model: str = '', on_stdout: Callable[[str], object] | None = None, on_stderr: Callable[[str], object] | None = None, cancel: CancelToken | None = None) -> tuple[int, str, str]:
    """
    Run the MiniZinc driver in-process with command-line `args`.

    `model` is model source text, used in place of a model file.
    Each output line goes to `on_stdout` / `on_stderr` if given;
    otherwise it is collected.

    Returns (exit_code, stdout, stderr). Collected streams are '' when
    a callback was given. exit_code is CANCELLED if `cancel` stopped
    the run. Raises KeyboardInterrupt on SIGINT, or the first exception
    a callback raised.
    """
