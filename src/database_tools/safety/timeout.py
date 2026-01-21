"""Query timeout enforcement."""

import time
from contextlib import contextmanager


class TimeoutHandler:
    """
    Handles query timeout enforcement using different mechanisms.

    For SQLite, uses set_progress_handler.
    For other databases, can use connection timeout settings.
    """

    def __init__(self, timeout_seconds: int = 30):
        """
        Initialize timeout handler.

        Args:
            timeout_seconds: Maximum query execution time in seconds.
        """
        self.timeout_seconds = timeout_seconds
        self._start_time: float | None = None
        self._timed_out = False

    def start(self) -> None:
        """Start the timeout timer."""
        self._start_time = time.time()
        self._timed_out = False

    def check(self) -> bool:
        """
        Check if timeout has been exceeded.

        Returns:
            True if timeout exceeded, False otherwise.
        """
        if self._start_time is None:
            return False

        elapsed = time.time() - self._start_time
        if elapsed > self.timeout_seconds:
            self._timed_out = True
            return True

        return False

    def reset(self) -> None:
        """Reset the timeout timer."""
        self._start_time = None
        self._timed_out = False

    @property
    def elapsed(self) -> float:
        """Get elapsed time since start (in seconds)."""
        if self._start_time is None:
            return 0.0
        return time.time() - self._start_time

    def progress_handler(self) -> int:
        """
        Progress handler for SQLite.

        Returns:
            0 to continue, 1 to abort.
        """
        return 1 if self.check() else 0


@contextmanager
def timeout_context(timeout_seconds: int):
    """
    Context manager for query timeout.

    Args:
        timeout_seconds: Maximum execution time.

    Yields:
        TimeoutHandler instance.

    Example:
        with timeout_context(30) as handler:
            handler.start()
            # Execute query
            if handler.check():
                raise TimeoutError("Query exceeded timeout")
    """
    handler = TimeoutHandler(timeout_seconds)
    try:
        yield handler
    finally:
        handler.reset()
