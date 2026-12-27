"""Spreads a daily allowance of AI requests evenly over the day."""
import time


class Pacer:
    def __init__(self) -> None:
        self.last: float | None = None

    def ready(self, daily_budget: int) -> bool:
        if daily_budget <= 0:
            return False
        return self.last is None or time.monotonic() - self.last >= 86400 / daily_budget

    def used(self) -> None:
        self.last = time.monotonic()
