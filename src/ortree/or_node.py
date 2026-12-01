"""OR-tree search node."""
from core.assignment import Assignment

class OrNode:
    # One search node describes a partial timetable and what remains to schedule.
    # ORTreeSearch supplies separate containers for each child branch.
    def __init__(self, assignment: Assignment, unassigned: set):
        self.assignment = assignment
        self.unassigned = unassigned
        self.children = []  # Alternative placements for the next selected component.
        self.status = "?"  # Unresolved; "yes" and "no" mark successful and failed leaves.
