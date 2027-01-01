import threading
import time

import pytest

from sanad.shared.time_limit import TimeLimit, TookTooLong


class Flaky:
    def __init__(self, *steps):
        self.steps, self.calls = list(steps), 0

    def __call__(self):
        self.calls += 1
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def test_a_second_try_hides_one_failure():
    work = Flaky(ConnectionError("gone"), "ok")
    assert TimeLimit().run(work, tries=2) == "ok" and work.calls == 2


def test_without_a_second_try_the_failure_comes_through():
    work = Flaky(ConnectionError("gone"), "ok")
    with pytest.raises(ConnectionError):
        TimeLimit().run(work)
    assert work.calls == 1


@pytest.mark.parametrize("tries", [1, 2])
def test_slow_work_ends_within_the_limit_however_often_it_is_tried(tries):
    release, started = threading.Event(), time.perf_counter()
    with pytest.raises(TookTooLong):
        TimeLimit(0.2).run(lambda: release.wait(5), tries)
    assert time.perf_counter() - started < 1
    release.set()
