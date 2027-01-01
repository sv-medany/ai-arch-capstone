"""Nothing we call may keep a person waiting. Slow work is given up on, and reads get a second try."""
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from typing import TypeVar

T = TypeVar("T")


class TookTooLong(Exception):
    """No answer in time."""


class TimeLimit:
    """The tries share the time, so a call with two tries still ends within the limit."""

    def __init__(self, seconds: float = 2, workers: int = 16):
        self.seconds, self.pool = seconds, ThreadPoolExecutor(workers, thread_name_prefix="limited")

    def run(self, work: Callable[[], T], tries: int = 1) -> T:
        for left in reversed(range(tries)):
            waiting = self.pool.submit(work)
            try:
                return waiting.result(self.seconds / tries)
            except Exception as error:
                late = isinstance(error, TimeoutError) and not waiting.done()
                waiting.cancel()
                if not left:
                    if late:
                        raise TookTooLong(f"no answer within {self.seconds:g} seconds") from error
                    raise
                logging.getLogger(__name__).warning("trying again: %r", error)
        raise ValueError("tries must be at least 1")
