"""Shared search time budget."""

from time import monotonic


class TimeBudget:
    # Works just like StepBudget (same expired and consume), so neither search had to change
    # Difference is it watches the clock instead of counting steps
    def __init__(self, seconds):
        if seconds <= 0:
            raise ValueError("Time limit has to be more than 0 seconds")

        # monotonic is a clock that never jumps backwards, so it's the safe one for timing stuff
        self.deadline = monotonic() + seconds

    def expired(self) -> bool:
        return monotonic() >= self.deadline

    def consume(self) -> None:
        # Nothing to count here, the clock does all the work for us :)
        return None
