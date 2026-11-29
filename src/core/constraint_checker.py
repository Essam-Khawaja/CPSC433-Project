"""Hard-constraint checks: canAssign, legalSlots, and isValid."""
from core.assignment import Assignment

class ConstraintChecker:
    # TODO: Centralize all hard-rule decisions here (proposal Secs. 2.1-2.2).
    # Planned validateProblem, called once before either search:
    # 1. Reject duplicate component IDs and duplicate (kind, day, start) slots.
    # 2. Validate original clock text, weekday sets, durations, and permitted start grids:
    #    LEC MO: 8:00..20:00 every 60 minutes; TU: 8:00..18:30 every 90.
    #    TUT MO/TU: 8:00..20:00 every 60; FR: 8:00..18:00 every 120.
    # 3. Reject negative capacities/minimums and AL capacity above total capacity.
    # 4. Reject self-incompatibility and invalid mandatory references/types.
    # 5. Verify each triggered 851/913 assessment was generated exactly once.
    # Preserve all fixed-assignment statements; contradictory ones have no legal placement.
    # An unavailable assessment room means infeasibility, not invented capacity.
    #
    # Planned allowsPlacement(component, slot), independent of current occupancy:
    # 1. Require a known component and a registered slot of the correct type.
    # 2. C5: require AL availability when the component needs active learning.
    # 3. C8: match every mandatory assignment supplied for this component.
    # 4. C9: reject its unwanted slots.
    # 5. C10: require a start >= 18:00 for LEC 9 sections and attached tutorials.
    # 6. C12: reject the TU 11:00 lecture slot.
    # 7. C13: require each special assessment at TU/TH 18:00-19:00.
    # Planned candidateSlots(component): filter registered slots through allowsPlacement.
    #
    # Planned mustNotOverlap(a, b), evaluated symmetrically:
    # 1. C6: match a tutorial to its named lecture, or every section if shared.
    # 2. C7: recognize either ordering of an explicit incompatibility.
    # 3. C11: recognize any two 500-level lectures, across all programs.
    # 4. C13: link each special assessment to every component of its source course.
    # Keep any lookup indexes here; do not depend on ProblemInst's filtered domains
    # or augmented conflict graph to decide whether a hard rule holds.
    def __init__(self, prob):
        self.prob = prob

    def allowsPlacement(self, component, slot):
        """Check rules that depend only on this component and slot."""
        if component not in self.prob.components:
            return False

        if component.is_lecture():
            registered_slots = self.prob.lec_slots
            expected_kind = "LEC"
        else:
            registered_slots = self.prob.tut_slots
            expected_kind = "TUT"

        if slot not in registered_slots or slot.kind != expected_kind:
            return False

        if component.al_required and slot.al_max_capacity <= 0:
            return False

        # Check every fixed statement. Two different required slots
        # for one component mean neither slot can satisfy both.
        for fixed_component, fixed_slot in self.prob.partial:
            if fixed_component is component and fixed_slot is not slot:
                return False

        if (component, slot) in self.prob.unwanted:
            return False

        if component.is_evening and slot.start < 18 * 60:
            return False

        if component.is_lecture() and slot.day == "TU" and slot.start == 11 * 60:
            return False

        if component in self.prob.special_bookings:
            if slot.day != "TU" or slot.start != 18 * 60:
                return False

        return True

    def candidateSlots(self, component):
        """Return individually allowed slots in their original order."""
        if component.is_lecture():
            slots = self.prob.lec_slots
        else:
            slots = self.prob.tut_slots

        return [
            slot for slot in slots
            if self.allowsPlacement(component, slot)
        ]

    def canAssign(self, component, slot, assignment):
        # TODO: Replace the domain/graph dependency with the centralized helpers.
        # 1. Reject a component already present in this consistent partial assignment.
        # 2. Reject a placement unless allowsPlacement accepts it.
        # 3. C1/C2: check total occupancy after adding the component.
        # 4. C3/C4: also check AL occupancy if required; AL uses total capacity too.
        # 5. For each placed component, reject overlapping slots when mustNotOverlap.
        # 6. Otherwise accept; callers must maintain counts through Assignment.add/remove.
        # If component in placements already
        if component in assignment.placements:
            return False

        # If slot is not in domain
        if not self.allowsPlacement(component, slot):
            return False

        # If slot has exceeded slot capacity
        if assignment.counts.get(slot, 0) + 1 > slot.max_capacity:
            return False

        # If component needs active learning, check if it has capacity still
        if component.al_required:
            if assignment.al_counts.get(slot, 0) + 1 > slot.al_max_capacity:
                return False

        for otherComp in self.prob.conflicts[component]:
            if otherComp in assignment.placements:
                otherSlot = assignment.placements[otherComp]

                if slot.overlaps(otherSlot):
                    return False

        return True

    def legalSlots(self, component, assignment):
        # TODO: Iterate checker.candidateSlots(component), not prob.domain(component).
        # Keep only slots accepted by canAssign against the current partial assignment.
        # Start with an empty list.
        final_slots = []

        # Visit each slot in the component's domain.
        for slot in self.candidateSlots(component):
            # Check if we can assign the component in a slot.
            if self.canAssign(component, slot, assignment):
                # If yes, add that slot.
                final_slots.append(slot)

        # Return the collected slots after the loop finishes.
        return final_slots


    def isConsistent(self, assignment):
        # TODO: Keep rebuilding from placements through the same canAssign checks.
        # Recompute counts in temp; do not trust the supplied assignment's cached counts.
        temp = Assignment()

        for component, slot in assignment.placements.items():
            if component not in self.prob.components:
                return False

            if not self.canAssign(component, slot, temp):
                return False

            temp.add(component, slot)

        return True

    def isValid(self, assignment):
        # TODO: Require every expected component, including generated assessments, once.
        # Then use isConsistent; do not maintain a separate copy of the hard rules.
        '''
        First check: is the timetable complete?
        assignments.placements is a dictionary mapping components to slots. Iterating over a dictionary gives its keys, so this produces the set of assigned components.
        self.prob.components contains every component that needs scheduling.

        Second check: are the placements consistent?
        This checks whether the placements violate any hard mistakes.
        '''
        return set(assignment.placements) == set(self.prob.components) and self.isConsistent(assignment)
