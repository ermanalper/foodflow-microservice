from datetime import datetime, timedelta

import pytest

from infrastructure.system_clock import SystemClock


@pytest.mark.parametrize("start_at", [None, datetime(2026, 11, 20, 21, 30)])
def test_clock_runs_on_from_its_start(start_at: datetime | None) -> None:
    expected = start_at or datetime.now()
    assert timedelta(0) <= SystemClock(start_at).now() - expected < timedelta(seconds=5)
