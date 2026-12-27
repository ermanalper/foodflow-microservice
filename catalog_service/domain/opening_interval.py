from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class OpeningInterval:
    start: time
    end: time

    def crosses_midnight(self) -> bool:
        return self.end < self.start
