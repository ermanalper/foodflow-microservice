from datetime import datetime, timedelta

from domain.clock import Clock


# Runs on from start_at, or shows the real time if there is none
class SystemClock(Clock):
    def __init__(self, start_at: datetime | None) -> None:
        self._offset = timedelta(0) if start_at is None else start_at - datetime.now()

    def now(self) -> datetime:
        return datetime.now() + self._offset
