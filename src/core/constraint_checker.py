"""Hard constraints with one shared check for partial and complete timetables."""

from core.assignment import Assignment


class ConstraintChecker:
    # TODO: Validate duplicate definitions and permitted slot patterns before search.
    def __init__(self, prob):
        self.prob = prob

    def checkConstraints(self, assignment, requireComplete=False):
        """Check proposal C1-C13 using placements, not cached counts or conflicts."""
        # Find all the placements in the problem
        placements = assignment.placements

        # Check if all the components are within placements; just sanity check
        for component in placements:
            if component not in self.prob.components:
                return False

        # requireComplete means we require a complete timetable
        if requireComplete:
            for component in self.prob.components:
                if component not in placements:
                    return False

        # C7: check explicit incompatibilities in either input ordering
        for firstComponent, secondComponent in self.prob.not_compatible:
            # We use is to check if the object is the same, the standard equivalent sign does not work since it would check for the values being same (__eq__)
            if firstComponent is secondComponent:
                return False

            # If it is not placed yet, then skip
            if firstComponent not in placements:
                continue

            if secondComponent not in placements:
                continue

            # Assign the slots
            firstSlot = placements[firstComponent]
            secondSlot = placements[secondComponent]

            # If they overlap, then no work
            if firstSlot.overlaps(secondSlot):
                return False

        # C13: required assessment objects must exist even in a partial timetable
        assessmentCourses = {
            851: 351,
            913: 413,
        }
        assessmentSources = {}

        # I won't lie, I did not write the bottom code on my own. This is AI pseudocode, still haven't understood it
        # It makes sure the special booking constraints work
        for bookingNumber, sourceNumber in assessmentCourses.items():
            sourceRequested = False

            for lecture in self.prob.lectures:
                if lecture.program != "CPSC":
                    continue

                if lecture.number == sourceNumber:
                    sourceRequested = True
                    break

            if not sourceRequested:
                continue

            matchingBookings = []

            for booking in self.prob.special_bookings:
                if booking.program != "CPSC":
                    continue

                if booking.number != bookingNumber:
                    continue

                matchingBookings.append(booking)

            if len(matchingBookings) != 1:
                return False

            booking = matchingBookings[0]

            if booking not in self.prob.tutorials:
                return False

            if booking not in self.prob.components:
                return False

            assessmentSources[booking] = sourceNumber

        for booking in self.prob.special_bookings:
            if booking not in assessmentSources:
                return False

        # Keep track of count so that we can see when we've exceeded capacity
        roomCounts = {}
        alRoomCounts = {}

        for component, slot in placements.items():
            # Check what kind of component it is and then make sure to update the variables to it
            if component.is_lecture():
                registeredSlots = self.prob.lec_slots
                expectedKind = "LEC"
            else:
                registeredSlots = self.prob.tut_slots
                expectedKind = "TUT"

            # Check to see if the slot we are using isn't for the corresponding type of component
            if slot not in registeredSlots:
                return False

            if slot.kind != expectedKind:
                return False

            # C1/C2: total capacity includes active-learning components.
            roomCounts[slot] = roomCounts.get(slot, 0) + 1

            # Check if count has exceeded capacity
            if roomCounts[slot] > slot.max_capacity:
                return False

            if component.al_required:
                # C5: active-learning availability.
                if slot.al_max_capacity <= 0:
                    return False

                # C3/C4: active-learning capacity.
                alRoomCounts[slot] = alRoomCounts.get(slot, 0) + 1

                if alRoomCounts[slot] > slot.al_max_capacity:
                    return False

            # C8: preserve every mandatory assignment.
            for fixedComponent, fixedSlot in self.prob.partial:
                if fixedComponent is not component: # Check if it is this current component, otherwise skip it until it is
                    continue

                if fixedSlot is not slot:   # If the fixed slot does not exist within the capable slots of this fixed component, then constraint failed
                    return False

            # C9: unwanted slots; just check to see if we assigned anything unwanted
            if (component, slot) in self.prob.unwanted:
                return False

            # C10: evening sections and explicitly attached tutorials
            if component.is_evening:
                if slot.start < 18 * 60:
                    return False

            # C12: Tuesday/Thursday department meeting
            if component.is_lecture():
                if slot.day == "TU":
                    if slot.start == 11 * 60:
                        return False

            # C13: validated TU tutorial slots represent Tuesday and Thursday
            # This enforces the required time for special CPSC 851 and CPSC 913 assessments
            # Must start at 18:00 and end in an hour
            if component in assessmentSources:
                if slot.kind != "TUT":
                    return False

                if slot.day != "TU":
                    return False

                # All of our time is stored in minutes for ease of comparison
                # Check if the start time is 18:00, if not this constraint failed
                if slot.start != 18 * 60:
                    return False

                if slot.end != 19 * 60:
                    return False

        # C6: check if tutorials conflict with their lectures
        for tutorial in self.prob.tutorials:
            if tutorial not in placements:
                continue

            tutorialSlot = placements[tutorial]

            for lecture in self.prob.lectures:
                if lecture not in placements:
                    continue

                if lecture.program != tutorial.program:
                    continue

                if lecture.number != tutorial.number:
                    continue

                if tutorial.lec_section is not None:
                    if tutorial.lec_section != lecture.section:
                        continue

                lectureSlot = placements[lecture]

                if tutorialSlot.overlaps(lectureSlot):
                    return False

        # C11: no scheduled 500 level courses should overlap
        fiveHundredLectures = []

        for lecture in self.prob.lectures:
            if lecture.number < 500:
                continue

            if lecture.number >= 600:
                continue

            if lecture not in placements:
                continue

            fiveHundredLectures.append(lecture)

        # A smarter man might be able to use sets here so that we do not have O(n^2) complexity, but I am not that man
        # Just check to see if they overlap
        for firstIndex in range(len(fiveHundredLectures)):
            firstLecture = fiveHundredLectures[firstIndex]
            firstSlot = placements[firstLecture]

            for secondIndex in range(firstIndex + 1, len(fiveHundredLectures)):
                secondLecture = fiveHundredLectures[secondIndex]
                secondSlot = placements[secondLecture]

                if firstSlot.overlaps(secondSlot):
                    return False

        # C13: assessments cannot overlap components of their source course
        for booking, sourceNumber in assessmentSources.items():
            if booking not in placements:
                continue

            bookingSlot = placements[booking]

            for component in self.prob.components:
                if component not in placements:
                    continue

                if component.program != "CPSC":
                    continue

                if component.number != sourceNumber:
                    continue

                componentSlot = placements[component]

                if bookingSlot.overlaps(componentSlot):
                    return False

        return True

    def allowsPlacement(self, component, slot):
        """Check the component alone, without changing any real assignment."""
        candidate = Assignment()
        candidate.placements[component] = slot
        return self.checkConstraints(candidate)

    def candidateSlots(self, component):
        """Return individually allowed slots in their original order."""
        if component not in self.prob.components:
            return []

        if component.is_lecture():
            slots = self.prob.lec_slots
        else:
            slots = self.prob.tut_slots

        allowedSlots = []

        for slot in slots:
            if not self.allowsPlacement(component, slot):
                continue

            allowedSlots.append(slot)

        return allowedSlots

    # This function now just uses the checkConstraints function to work
    def canAssign(self, component, slot, assignment):
        if component in assignment.placements:
            return False

        candidate = Assignment()
        candidate.placements = assignment.placements.copy()
        candidate.placements[component] = slot
        return self.checkConstraints(candidate)

    def legalSlots(self, component, assignment):
        legalSlots = []

        for slot in self.candidateSlots(component):
            if not self.canAssign(component, slot, assignment):
                continue

            legalSlots.append(slot)

        return legalSlots

    def isConsistent(self, assignment):
        return self.checkConstraints(assignment)

    def isValid(self, assignment):
        return self.checkConstraints(assignment, requireComplete=True)
