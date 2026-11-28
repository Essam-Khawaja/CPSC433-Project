"""Set-based search result."""

from core.assignment import Assignment
class SetResult:
    def __init__(self, outcome: str, assignment: Assignment, score: int) -> None:
        # Check if outcome in right format
        if outcome not in ("ZERO_PENALTY", "LOCAL_OPTIMUM", "TIMEOUT"):
            raise ValueError(f"Invalid set-based search outcome: {outcome}")

        self.outcome = outcome
        self.assignment = assignment
        self.score = score
