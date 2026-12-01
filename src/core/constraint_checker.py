"""Hard constraints with one shared check for partial and complete timetables."""

from core.assignment import Assignment
from model.parser import toMinutes

class ConstraintChecker:
    # TODO: Validate duplicate definitions and permitted slot patterns before search.
    def __init__(self, prob):
        self.prob = prob

        # Dictionary lookups are much faster than searching the component list.
        self.knownComponents = {}

        for component in self.prob.components:
            self.knownComponents[component] = True

        # Work out what matters for each class once, so checkChange doesn't have to
        # read through every list again millions of times (see buildLookups)
        self.buildLookups()

    def buildLookups(self):
        """Look stuff up once at the start, since the input never changes during the search."""

        # Which kind each registered slot is ("LEC" or "TUT")
        self.slotKinds = {}

        for slot in self.prob.lec_slots:
            self.slotKinds[slot] = "LEC"

        for slot in self.prob.tut_slots:
            self.slotKinds[slot] = "TUT"

        # C8: class -> slots it's fixed to (more than one different slot means impossible)
        self.fixedSlots = {}

        for component, slot in self.prob.partial:
            if component not in self.fixedSlots:
                self.fixedSlots[component] = []

            self.fixedSlots[component].append(slot)

        # C9: class -> slots it doesn't want
        self.unwantedSlots = {}

        for component, slot in self.prob.unwanted:
            if component not in self.unwantedSlots:
                self.unwantedSlots[component] = []

            self.unwantedSlots[component].append(slot)

        # Class -> every other class it must never overlap (C6, C7, C11, C13 all go in here)
        self.clashes = {}

        for component in self.prob.components:
            self.clashes[component] = []

        # C7: incompatible lines. A class listed against itself can never work, and the old
        # loop said no to every placement in that case, so remember it with a flag
        self.hasSelfIncompatibility = False

        for firstComponent, secondComponent in self.prob.not_compatible:
            if firstComponent is secondComponent:
                self.hasSelfIncompatibility = True
                continue

            self.addClash(firstComponent, secondComponent)

        # C6: each tutorial against its lecture(s). Sort lectures by course first so we
        # don't compare every tutorial with every lecture
        lecturesByCourse = {}

        for lecture in self.prob.lectures:
            course = (lecture.program, lecture.number)

            if course not in lecturesByCourse:
                lecturesByCourse[course] = []

            lecturesByCourse[course].append(lecture)

        for tutorial in self.prob.tutorials:
            course = (tutorial.program, tutorial.number)

            for lecture in lecturesByCourse.get(course, []):
                # A tutorial that names a section only clashes with that section,
                # a shared one (no LEC) clashes with every section
                if tutorial.lec_section is not None:
                    if tutorial.lec_section != lecture.section:
                        continue

                self.addClash(tutorial, lecture)

        # C11: every pair of 500-level lectures
        fiveHundredLectures = []

        for lecture in self.prob.lectures:
            if lecture.number < 500:
                continue

            if lecture.number >= 600:
                continue

            fiveHundredLectures.append(lecture)

        for i in range(len(fiveHundredLectures)):
            for j in range(i + 1, len(fiveHundredLectures)):
                self.addClash(fiveHundredLectures[i], fiveHundredLectures[j])

        # C13: each assessment booking against everything from its source course
        assessmentCourses = {
            851: 351,
            913: 413,
        }

        for booking in self.prob.special_bookings:
            sourceNumber = assessmentCourses.get(booking.number)

            if sourceNumber is None:
                continue

            for component in self.prob.components:
                if component.program != "CPSC":
                    continue

                if component.number != sourceNumber:
                    continue

                self.addClash(booking, component)

    def addClash(self, firstComponent, secondComponent):
        # Clashes go both ways, so add each class to the other one's list
        if firstComponent not in self.clashes:
            self.clashes[firstComponent] = []

        if secondComponent not in self.clashes:
            self.clashes[secondComponent] = []

        self.clashes[firstComponent].append(secondComponent)
        self.clashes[secondComponent].append(firstComponent)

    def validateProblem(self):
        """Raise ValueError if the problem definition is malformed."""

        # A component can't be incompatible with itself.
        for first, second in self.prob.not_compatible:
            if first is second:
                raise ValueError(f"{first} is listed as incompatible with itself")

        # Each lecture or tutorial needs a unique ID.
        component_ids = set()
        for component in self.prob.components:
            if component.id in component_ids:
                raise ValueError(f"Duplicate component ID: {component.id}")
            component_ids.add(component.id)

        # For each slot type and day, list the valid starts, meeting days, and duration.
        patterns = {
            ("LEC", "MO"): (range(480, 1260, 60), {"M", "W", "F"}, 60),
            ("LEC", "TU"): (range(480, 1200, 90), {"T", "R"}, 90),
            ("TUT", "MO"): (range(480, 1260, 60), {"M", "W"}, 60),
            ("TUT", "TU"): (range(480, 1260, 60), {"T", "R"}, 60),
            ("TUT", "FR"): (range(480, 1200, 120), {"F"}, 120),
        }

        seen_slots = set()
        for expected_kind, slots in (("LEC", self.prob.lec_slots), ("TUT", self.prob.tut_slots),):
            for slot in slots:
                pattern = patterns.get((slot.kind, slot.day))
                if slot.kind != expected_kind or pattern is None:
                    raise ValueError(f"Invalid slot kind or day: {slot}")

                allowed_starts, days, duration = pattern
                start = toMinutes(slot.start_time)
                if (
                    start not in allowed_starts
                    or slot.start != start
                    or slot.days != days
                    or slot.end != start + duration
                ):
                    raise ValueError(f"Invalid slot pattern: {slot.kind} {slot}")

                # Lectures and tutorials can start at the same time, so include its kind.
                key = (slot.kind, slot.day, start)
                if key in seen_slots:
                    raise ValueError(f"Duplicate slot: {slot.kind} {slot}")
                seen_slots.add(key)

                # Keep the desired minimum flexible; it's a soft target.
                capacities = (slot.max_capacity, slot.min_desired, slot.al_max_capacity)
                if any(type(value) is not int or value < 0 for value in capacities):
                    raise ValueError(f"Slot capacities must be nonnegative integers: {slot}")

                if slot.al_max_capacity > slot.max_capacity:
                    raise ValueError(f"Active-learning capacity exceeds total: {slot}")

        # Fixed assignments must use a known component and a slot of the right type.
        for component, slot in self.prob.partial:
            if component not in self.prob.components:
                raise ValueError(f"Unknown component in fixed assignment: {component}")

            if component.is_lecture():
                slots = self.prob.lec_slots
            else:
                slots = self.prob.tut_slots

            if slot not in slots:
                raise ValueError(f"Invalid fixed slot for {component}: {slot}")

        # Work out which assessments the requested courses need.
        expected_bookings = set()
        for source, assessment in ((351, 851), (413, 913)):
            if any(
                lecture.program == "CPSC" and lecture.number == source
                for lecture in self.prob.lectures
            ):
                expected_bookings.add(f"CPSC {assessment}")

        # Check that each required assessment was added exactly once.
        # Compare by course number, since a listed booking can be named a bit differently
        # (like "CPSC 851 LEC 01 TUT 01" instead of "CPSC 851 TUT 01")
        actual_bookings = set()
        for booking in self.prob.special_bookings:
            if booking not in self.prob.tutorials or booking not in self.prob.components:
                raise ValueError(f"Assessment is not registered: {booking}")
            booking_course = f"CPSC {booking.number}"
            if booking_course in actual_bookings:
                raise ValueError(f"Duplicate assessment booking: {booking.id}")
            actual_bookings.add(booking_course)

        if actual_bookings != expected_bookings:
            raise ValueError(
                f"Incorrect assessment bookings: expected {sorted(expected_bookings)}, "
                f"got {sorted(actual_bookings)}"
            )

    def findCapacityProblem(self):
        """Quick counting checks done before the search. Returns why no timetable can exist,
        or None if these checks can't rule one out (the OR-tree still has the final say).

        Without this, an input with one class too many (17 lectures, 16 lecture rooms) makes
        the OR-tree try every order of the same doomed placements until the 55s run out.
        Each check here only uses rules that hold in every valid timetable, so it can
        never call a solvable input impossible.
        """
        # The slots each class could use if it were the only one placed
        # (fixed slot, unwanted, evening, AL rooms, Tuesday meeting, 851/913 time, 0-room slots)
        emptyTimetable = Assignment()
        options = {}

        for component in self.prob.components:
            options[component] = self.legalSlots(component, emptyTimetable)

        lectures = self.prob.lectures
        tutorials = self.prob.tutorials
        alLectures = [lecture for lecture in lectures if lecture.al_required]
        alTutorials = [tutorial for tutorial in tutorials if tutorial.al_required]
        # C11: two different 500-level lectures can never share a slot (a slot overlaps itself),
        # so each lecture slot takes at most one of them
        fiveHundreds = [lecture for lecture in lectures if 500 <= lecture.number < 600]

        def allRooms(slot):
            return slot.max_capacity

        def alRooms(slot):
            return slot.al_max_capacity

        def oneRoom(slot):
            return min(1, slot.max_capacity)

        checks = (
            (lectures, allRooms, "lectures fit in the lecture rooms they're allowed to use"),
            (tutorials, allRooms, "tutorials fit in the tutorial rooms they're allowed to use"),
            (alLectures, alRooms, "active learning lectures fit in the active learning rooms they're allowed to use"),
            (alTutorials, alRooms, "active learning tutorials fit in the active learning rooms they're allowed to use"),
            (fiveHundreds, oneRoom, "500-level lectures can each get a lecture slot of their own"),
        )

        for components, roomsIn, what in checks:
            placed = self.mostThatFit(components, options, roomsIn)

            if placed < len(components):
                return f"Only {placed} of {len(components)} {what}."

        return None

    def mostThatFit(self, components, options, roomsIn):
        """How many of these classes can be placed at once if the only rule is the room count
        roomsIn(slot). Like the counting argument "17 lectures don't fit in 16 rooms", but it
        also knows each class can only use its own options.

        This is bipartite matching: place classes one at a time, and if every slot a class can
        use is full, try to bump someone already there into another slot they can use.
        """
        using = {}  # slot -> classes we've put there so far

        def tryToPlace(component, visited):
            for slot in options[component]:
                if slot in visited:
                    continue

                visited.add(slot)
                users = using.setdefault(slot, [])

                # A free room, easy
                if len(users) < roomsIn(slot):
                    users.append(component)
                    return True

                # Full, but maybe someone here can move somewhere else to make room
                for index, other in enumerate(users):
                    if tryToPlace(other, visited):
                        users[index] = component
                        return True

            return False

        placed = 0

        for component in components:
            if tryToPlace(component, set()):
                placed = placed + 1

        return placed

    def checkConstraints(self, assignment, requireComplete=False):
        """Check proposal C1-C13 using placements, not cached counts or conflicts."""
        # Find all the placements in the problem
        placements = assignment.placements

        # Check if all the components are within placements; just sanity check
        for component in placements:
            if component not in self.knownComponents:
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

        # Each requested source course must have exactly one registered assessment.
        # Record its source course here so later checks enforce the fixed time
        # and reject overlaps with any lecture, tutorial, or lab of that course.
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

        # Check each unordered pair once: every 500-level lecture must avoid
        # all other 500-level lectures, including those in different programs.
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

    def checkChange(self, component, slot, assignment):
        """Smaller checkConstraints: check only the rules involving one new placement.

        Assumes everything already in the assignment was valid before this placement.
        Same rules as before, just using the lookups made in buildLookups.
        """
        placements = assignment.placements

        # C7: a class incompatible with itself means nothing can ever be placed
        if self.hasSelfIncompatibility:
            return False

        if component not in self.knownComponents:
            return False

        if component in placements:
            return False

        # Correct slot type, and the slot must come from the input
        if component.is_lecture():
            expectedKind = "LEC"
        else:
            expectedKind = "TUT"

        if self.slotKinds.get(slot) != expectedKind:
            return False

        if slot.kind != expectedKind:
            return False

        # C1/C2: total capacity, including active-learning components
        if assignment.counts.get(slot, 0) + 1 > slot.max_capacity:
            return False

        if component.al_required:
            # C5: active-learning availability
            if slot.al_max_capacity <= 0:
                return False

            # C3/C4: active-learning capacity
            if assignment.al_counts.get(slot, 0) + 1 > slot.al_max_capacity:
                return False

        # C8: every mandatory assignment for this component must match
        for fixedSlot in self.fixedSlots.get(component, []):
            if fixedSlot is not slot:
                return False

        # C9: unwanted slots
        if slot in self.unwantedSlots.get(component, []):
            return False

        # C10: evening sections and their attached tutorials
        if component.is_evening:
            if slot.start < 18 * 60:
                return False

        # C12: Tuesday/Thursday department meeting
        if component.is_lecture():
            if slot.day == "TU":
                if slot.start == 11 * 60:
                    return False

        # C13: special assessments meet Tuesday/Thursday 18:00-19:00
        if component in self.prob.special_bookings:
            if slot.day != "TU":
                return False

            if slot.start != 18 * 60:
                return False

            if slot.end != 19 * 60:
                return False

        # C6, C7, C11, C13: only look at classes this one could actually clash with
        for otherComponent in self.clashes.get(component, []):
            if otherComponent not in placements:
                continue

            if slot.overlaps(placements[otherComponent]):
                return False

        return True

    def allowsPlacement(self, component, slot):
        """Check the component alone, without changing any real assignment."""
        candidate = Assignment()
        candidate.placements[component] = slot
        return self.checkConstraints(candidate)

    def candidateSlots(self, component):
        """Return individually allowed slots in their original order."""
        if component not in self.knownComponents:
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

    # This function now uses checkChange, which only checks the new placement
    def canAssign(self, component, slot, assignment):
        return self.checkChange(component, slot, assignment)

    def legalSlots(self, component, assignment):
        legalSlots = []

        if component.is_lecture():
            slots = self.prob.lec_slots
        else:
            slots = self.prob.tut_slots

        for slot in slots:
            if not self.checkChange(component, slot, assignment):
                continue

            legalSlots.append(slot)

        return legalSlots

    def isConsistent(self, assignment):
        return self.checkConstraints(assignment)

    def isValid(self, assignment):
        return self.checkConstraints(assignment, requireComplete=True)
