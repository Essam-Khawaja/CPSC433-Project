"""OR-tree search result."""
from core.assignment import Assignment

class OrResult:
    def __init__(self, outcome, assignment) -> None:
        self.outcome = outcome
        if outcome == "SUCCESS":
            self.assignment = assignment
        else:
            # Partial timetables cannot move on to hill climbing or be printed as solutions.
            self.assignment = None
