"""Gives us the neighbourhood of candidate slots for the move and swap extension rules"""
from core.assignment import Assignment
from .extension_rule import Move, Swap

class NeighbourhoodGenerator:
    def __init__(self, problem, checker) -> None:
        self.problem = problem
        self.checker = checker

    # Yield one candidate rule at a time for a complete, valid assignment.
    # Yielding allows us to iterate without having to store anything, since we do not exactly know how many slots there might be
    def candidateRules(self, current: Assignment):
        # Move and Swap validate their changed placements when applied to a timetable.
        components = self.problem.components

        # 1. Moves: try changing one component's slot.
        for component in components:
            old_slot = current.placements[component]

            for destination in self.checker.candidateSlots(component):
                if destination is old_slot:
                    continue
                yield Move(component, destination)

        # 2. Swaps: try exchanging the slots of two different components.
        for i in range(len(components)):
            for j in range (i+1, len(components)):
                a = components[i]
                b = components[j]

                slot_a = current.placements[a]
                slot_b = current.placements[b]

                if slot_a is slot_b:
                    continue

                # Lectures and tutorials use different slots, so swapping one with the other
                # always fails. Skipping them cuts out ~38% of the tries (small speedup, but free)
                if a.is_lecture() != b.is_lecture():
                    continue

                yield Swap(a, b)
