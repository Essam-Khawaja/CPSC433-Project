"""Timetable assignments and slot counters."""

from sqlite3 import SQLITE_BUSY_SNAPSHOT

# The object passed between the or-tree and the hill climber is an Assignment.
class Assignment:
    def __init__(self) -> None:
        # Dictionary mapping components (lectures, tutorials, labs) to their respective slots.
        self.placements: dict = {} #component -> slot
        # Dictionary mapping a slot to the number of components assigned to it. Needed to stay under max capacity.
        self.counts: dict = {} #slot -> number of assigned components
        # Dictionary mapping a slot to the number of AL components assigned to it.
        self.al_counts: dict = {} # slot -> number of assigned AL components

    # Add a component to our assignment.
    def add(self, component, slot) -> None:
        # Can't assign a component to two slots.
        if component in self.placements:
            raise ValueError(f"{component} is already assigned")

        # Create a new key-value pair in the dictionary with the component and slot.
        self.placements[component] = slot
        # Set the count of the slot to however many components are assigned to it or 0, and add 1.
        self.counts[slot] = self.counts.get(slot,0) + 1

        if component.al_required:
            self.al_counts[slot] = self.al_counts.get(slot,0) + 1

    def copy(self):
        new = Assignment()
        new.placements = self.placements.copy()
        new.counts = self.counts.copy()
        new.al_counts = self.al_counts.copy()
        return new

    # We also need a remove method.
    def remove(self, component):
        # Look up the component's current slot.
        slot = self.placements[component]
        # Delete the component's dictionary entry
        del self.placements[component]
        # Decrease the slot's occupancy.
        self.counts[slot] -= 1

        if component.al_required:
            self.al_counts[slot] = self.al_counts.get(slot,0) - 1
