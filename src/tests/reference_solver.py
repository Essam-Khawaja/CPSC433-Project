"""Tiny brute force solver, written separately from the real program on purpose.

It doesn't use any of our parser, checker or evaluator code, so if those have a bug the two
will disagree and a test catches it. It tries every possible timetable, so it always knows
the true best score, but only use it on small inputs (a handful of classes and slots).

Problems are plain Python data (see randomInstance), and toInputText turns the same data into
an input file for the real program, so both always solve exactly the same problem.

The rules follow the project description, plus our own interpretations:
- a pair counts as paired when both have the same day and start time
- lines about classes we never listed, or slots that aren't listed, get ignored
- CPSC 351 / 413 lectures add one CPSC 851 / 913 booking at TU 18:00 (a listed one gets reused)
"""

import random

from helpers import buildInput

# (kind, day) -> (meeting days, length in minutes)
meetingPatterns = {
    ("LEC", "MO"): ("MWF", 60),
    ("LEC", "TU"): ("TR", 90),
    ("TUT", "MO"): ("MW", 60),
    ("TUT", "TU"): ("TR", 60),
    ("TUT", "FR"): ("F", 120),
}

# assessment course -> course that triggers it
assessmentSources = {851: 351, 913: 413}


def minutesFromText(text):
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


class RefSlot:
    def __init__(self, kind, day, time, maxRooms, minRooms, alRooms):
        self.kind = kind
        self.day = day
        self.time = time
        self.start = minutesFromText(time)
        self.maxRooms = maxRooms
        self.minRooms = minRooms
        self.alRooms = alRooms
        days, length = meetingPatterns[(kind, day)]
        self.days = days
        self.end = self.start + length

    def overlaps(self, other):
        sharesDay = False

        for day in self.days:
            if day in other.days:
                sharesDay = True

        if not sharesDay:
            return False

        if self.end <= other.start:
            return False

        if other.end <= self.start:
            return False

        return True


class RefComponent:
    def __init__(self, componentId, alRequired, isLecture):
        self.id = componentId
        self.alRequired = alRequired
        self.isLecture = isLecture
        tokens = componentId.split()
        self.program = tokens[0]
        self.number = int(tokens[1])
        # Lectures: "CPSC 231 LEC 01". Tutorials: "CPSC 231 LEC 01 TUT 01" or "CPSC 231 TUT 01"
        self.section = None

        if tokens[2] == "LEC":
            self.section = tokens[3]

        self.isEvening = False

        if self.section is not None:
            self.isEvening = self.section.startswith("9")

        self.isAssessment = False


class RefProblem:
    def __init__(self, instance):
        self.lectureSlots = []
        self.tutorialSlots = []

        for day, time, maxRooms, minRooms, alRooms in instance["lectureSlots"]:
            self.lectureSlots.append(RefSlot("LEC", day, time, maxRooms, minRooms, alRooms))

        for day, time, maxRooms, minRooms, alRooms in instance["tutorialSlots"]:
            self.tutorialSlots.append(RefSlot("TUT", day, time, maxRooms, minRooms, alRooms))

        self.components = []
        self.byId = {}

        for componentId, alRequired in instance["lectures"]:
            self.addComponent(RefComponent(componentId, alRequired, True))

        for componentId, alRequired in instance["tutorials"]:
            self.addComponent(RefComponent(componentId, alRequired, False))

        self.addAssessments()

        # component -> list of components it was marked incompatible with (both directions)
        self.incompatibleWith = {}

        for component in self.components:
            self.incompatibleWith[component] = []

        for first, second in instance["notCompatible"]:
            if first not in self.byId:
                continue

            if second not in self.byId:
                continue

            self.incompatibleWith[self.byId[first]].append(self.byId[second])
            self.incompatibleWith[self.byId[second]].append(self.byId[first])

        self.unwanted = []

        for componentId, day, time in instance["unwanted"]:
            slot = self.findSlot(componentId, day, time)

            if slot is None:
                continue

            self.unwanted.append((self.byId[componentId], slot))

        self.preferences = []

        for day, time, componentId, value in instance["preferences"]:
            slot = self.findSlot(componentId, day, time)

            if slot is None:
                continue

            self.preferences.append((self.byId[componentId], slot, value))

        self.pairs = []

        for first, second in instance["pairs"]:
            if first not in self.byId:
                continue

            if second not in self.byId:
                continue

            self.pairs.append((self.byId[first], self.byId[second]))

        # component -> list of slots it was fixed to (two different ones means impossible)
        self.fixed = {}

        for componentId, day, time in instance["partial"]:
            if componentId not in self.byId:
                continue

            slot = self.findSlot(componentId, day, time)
            self.fixFor(self.byId[componentId], slot)

    def addComponent(self, component):
        self.components.append(component)
        self.byId[component.id] = component

    def addAssessments(self):
        for bookingNumber, sourceNumber in assessmentSources.items():
            triggered = False

            for component in self.components:
                if not component.isLecture:
                    continue

                if component.program != "CPSC":
                    continue

                if component.number == sourceNumber:
                    triggered = True

            if not triggered:
                continue

            booking = None

            for component in self.components:
                if component.isLecture:
                    continue

                if component.program != "CPSC":
                    continue

                if component.number == bookingNumber:
                    booking = component
                    break

            if booking is None:
                booking = RefComponent(f"CPSC {bookingNumber} TUT 01", False, False)
                self.addComponent(booking)

            booking.isAssessment = True
            booking.sourceNumber = sourceNumber

    def slotsFor(self, component):
        if component.isLecture:
            return self.lectureSlots

        return self.tutorialSlots

    def findSlot(self, componentId, day, time):
        component = self.byId.get(componentId)

        if component is None:
            return None

        for slot in self.slotsFor(component):
            if slot.day != day.upper():
                continue

            if slot.start == minutesFromText(time):
                return slot

        return None

    def fixFor(self, component, slot):
        if component not in self.fixed:
            self.fixed[component] = []

        self.fixed[component].append(slot)

    def allowedAlone(self, component, slot):
        # Everything that only depends on this one class and this one slot
        if slot.maxRooms == 0:
            return False

        if component.alRequired:
            if slot.alRooms == 0:
                return False

        for fixedSlot in self.fixed.get(component, []):
            if fixedSlot is not slot:
                return False

        for unwantedComponent, unwantedSlot in self.unwanted:
            if unwantedComponent is not component:
                continue

            if unwantedSlot is slot:
                return False

        if component.isEvening:
            if slot.start < 18 * 60:
                return False

        if component.isLecture:
            if slot.day == "TU":
                if slot.start == 11 * 60:
                    return False

        if component.isAssessment:
            if slot.day != "TU":
                return False

            if slot.start != 18 * 60:
                return False

        return True

    def mustNotOverlap(self, first, second):
        if second in self.incompatibleWith[first]:
            return True

        if self.isLectureAndItsTutorial(first, second):
            return True

        if self.isLectureAndItsTutorial(second, first):
            return True

        if self.isFiveHundredLecture(first):
            if self.isFiveHundredLecture(second):
                return True

        if self.isAssessmentAndSource(first, second):
            return True

        if self.isAssessmentAndSource(second, first):
            return True

        return False

    def isLectureAndItsTutorial(self, lecture, tutorial):
        if not lecture.isLecture:
            return False

        if tutorial.isLecture:
            return False

        if lecture.program != tutorial.program:
            return False

        if lecture.number != tutorial.number:
            return False

        if tutorial.section is None:
            return True

        return tutorial.section == lecture.section

    def isFiveHundredLecture(self, component):
        if not component.isLecture:
            return False

        if component.number < 500:
            return False

        return component.number < 600

    def isAssessmentAndSource(self, booking, component):
        if not booking.isAssessment:
            return False

        if component.program != "CPSC":
            return False

        return component.number == booking.sourceNumber

    def fits(self, component, slot, placements):
        # Can this class go in this slot, given what's already placed?
        if not self.allowedAlone(component, slot):
            return False

        rooms = 1
        alRooms = 0

        if component.alRequired:
            alRooms = 1

        for other, otherSlot in placements.items():
            if otherSlot is slot:
                rooms += 1

                if other.alRequired:
                    alRooms += 1

            if self.mustNotOverlap(component, other):
                if slot.overlaps(otherSlot):
                    return False

        if rooms > slot.maxRooms:
            return False

        if alRooms > slot.alRooms:
            if component.alRequired:
                return False

        return True

    def violations(self, placements):
        """Every hard rule a complete timetable breaks (empty list means it's valid)."""
        problems = []

        for component in self.components:
            if component not in placements:
                problems.append(f"{component.id} was never placed")

        rebuilt = {}

        for component, slot in placements.items():
            if not self.fits(component, slot, rebuilt):
                problems.append(f"{component.id} at {slot.day} {slot.time} breaks a hard rule")

            rebuilt[component] = slot

        return problems

    def score(self, placements, args):
        wMinFilled, wPref, wPair, wSecDiff, penLec, penTut, penPair, penSection = args

        minFilled = 0

        for slots, penalty in ((self.lectureSlots, penLec), (self.tutorialSlots, penTut)):
            for slot in slots:
                used = 0

                for placedSlot in placements.values():
                    if placedSlot is slot:
                        used += 1

                if used < slot.minRooms:
                    minFilled += (slot.minRooms - used) * penalty

        preference = 0

        for component, slot, value in self.preferences:
            if placements[component] is not slot:
                preference += value

        pair = 0

        for first, second in self.pairs:
            firstSlot = placements[first]
            secondSlot = placements[second]

            if firstSlot.day != secondSlot.day:
                pair += penPair
                continue

            if firstSlot.start != secondSlot.start:
                pair += penPair

        section = 0

        for firstIndex in range(len(self.components)):
            for secondIndex in range(firstIndex + 1, len(self.components)):
                first = self.components[firstIndex]
                second = self.components[secondIndex]

                if not first.isLecture:
                    continue

                if not second.isLecture:
                    continue

                if first.program != second.program:
                    continue

                if first.number != second.number:
                    continue

                if placements[first] is placements[second]:
                    section += penSection

        return wMinFilled * minFilled + wPref * preference + wPair * pair + wSecDiff * section

    def bestScore(self, args):
        """(best score, how many valid timetables). Best score is None if none are valid."""
        self.best = None
        self.validCount = 0
        self.search(0, {}, args)
        return self.best, self.validCount

    def search(self, index, placements, args):
        if index == len(self.components):
            self.validCount += 1
            value = self.score(placements, args)

            if self.best is None:
                self.best = value
            elif value < self.best:
                self.best = value

            return

        component = self.components[index]

        for slot in self.slotsFor(component):
            if not self.fits(component, slot, placements):
                continue

            placements[component] = slot
            self.search(index + 1, placements, args)
            del placements[component]

    def placementsFromRun(self, run):
        """Turn the program's printed timetable back into reference slots."""
        placements = {}

        for componentId, day, time in run.rows:
            component = self.byId.get(componentId)

            if component is None:
                return None

            slot = self.findSlot(componentId, day, time)

            if slot is None:
                return None

            placements[component] = slot

        return placements


def instanceFromText(text):
    """A simple reader for clean input files (like the ones largeInput makes).

    Its own little parser on purpose, so checking a big timetable doesn't depend on the
    program's parser being right. It doesn't handle any of the weird formatting cases.
    """
    sections = {}
    current = None

    for rawLine in text.splitlines():
        line = rawLine.strip()

        if not line:
            continue

        if line.endswith(":"):
            current = line[:-1].strip().lower()
            sections[current] = []
            continue

        fields = []

        for field in line.split(","):
            fields.append(field.strip())

        sections[current].append(fields)

    def rows(name):
        return sections.get(name, [])

    def isTrue(text):
        return text.lower() == "true"

    instance = {}
    keys = ("lectureSlots", "tutorialSlots", "lectures", "tutorials", "notCompatible",
            "unwanted", "preferences", "pairs", "partial")

    for key in keys:
        instance[key] = []

    for key, name in (("lectureSlots", "lecture slots"), ("tutorialSlots", "tutorial slots")):
        for day, time, maxRooms, minRooms, alRooms in rows(name):
            instance[key].append((day.upper(), time, int(maxRooms), int(minRooms), int(alRooms)))

    for key, name in (("lectures", "lectures"), ("tutorials", "tutorials")):
        for componentId, alRequired in rows(name):
            instance[key].append((" ".join(componentId.split()), isTrue(alRequired)))

    for first, second in rows("not compatible"):
        instance["notCompatible"].append((first, second))

    for componentId, day, time in rows("unwanted"):
        instance["unwanted"].append((componentId, day, time))

    for day, time, componentId, value in rows("preferences"):
        instance["preferences"].append((day, time, componentId, int(value)))

    for first, second in rows("pair"):
        instance["pairs"].append((first, second))

    for componentId, day, time in rows("partial assignments"):
        instance["partial"].append((componentId, day, time))

    return instance


def toInputText(instance, name="Random"):
    def slotRows(slots):
        rows = []

        for day, time, maxRooms, minRooms, alRooms in slots:
            rows.append(f"{day}, {time}, {maxRooms}, {minRooms}, {alRooms}")

        return rows

    def componentRows(components):
        rows = []

        for componentId, alRequired in components:
            rows.append(f"{componentId}, {str(alRequired).lower()}")

        return rows

    def joinRows(entries):
        rows = []

        for entry in entries:
            parts = []

            for part in entry:
                parts.append(str(part))

            rows.append(", ".join(parts))

        return rows

    return buildInput(
        name=name,
        lectureSlots=slotRows(instance["lectureSlots"]),
        tutorialSlots=slotRows(instance["tutorialSlots"]),
        lectures=componentRows(instance["lectures"]),
        tutorials=componentRows(instance["tutorials"]),
        notCompatible=joinRows(instance["notCompatible"]),
        unwanted=joinRows(instance["unwanted"]),
        preferences=joinRows(instance["preferences"]),
        pairs=joinRows(instance["pairs"]),
        partial=joinRows(instance["partial"]),
    )


# Pools the random problems pick from. Mixes in the tricky stuff on purpose:
# 500-level courses, evening sections (LEC 9x), shared tutorials, labs, and CPSC 351/413
coursePool = [
    ("CPSC", 231), ("CPSC", 231), ("SENG", 300), ("DATA", 201),
    ("CPSC", 501), ("DATA", 513), ("CPSC", 351), ("CPSC", 413),
]
sectionPool = ["01", "02", "91"]
lectureStarts = {"MO": range(480, 1260, 60), "TU": range(480, 1200, 90)}
tutorialStarts = {"MO": range(480, 1260, 60), "TU": range(480, 1260, 60),
                  "FR": range(480, 1200, 120)}


def pickSlots(rng, startsByDay, count):
    slots = []
    used = []

    while len(slots) < count:
        day = rng.choice(list(startsByDay))
        start = rng.choice(list(startsByDay[day]))

        if (day, start) in used:
            continue

        used.append((day, start))
        maxRooms = rng.randint(0, 3)
        alRooms = rng.randint(0, maxRooms)
        minRooms = rng.randint(0, 2)
        time = f"{start // 60}:{start % 60:02d}"
        slots.append((day, time, maxRooms, minRooms, alRooms))

    return slots


def randomInstance(rng, maxComponents=6, maxSlots=4):
    """A small random but valid input (so the program should never call it an input error)."""
    lectureSlots = pickSlots(rng, lectureStarts, rng.randint(1, maxSlots))
    tutorialSlots = pickSlots(rng, tutorialStarts, rng.randint(1, maxSlots))

    # Sometimes add the TU 18:00 tutorial slot, so 851/913 bookings have somewhere to go
    if rng.random() < 0.5:
        hasEvening = False

        for day, time, maxRooms, minRooms, alRooms in tutorialSlots:
            if day == "TU":
                if time == "18:00":
                    hasEvening = True

        if not hasEvening:
            tutorialSlots.append(("TU", "18:00", rng.randint(1, 3), 0, 0))

    lectures = []
    lectureIds = []

    for index in range(rng.randint(1, 3)):
        program, number = rng.choice(coursePool)
        lectureId = f"{program} {number} LEC {rng.choice(sectionPool)}"

        if lectureId in lectureIds:
            continue

        lectureIds.append(lectureId)
        lectures.append((lectureId, rng.random() < 0.2))

    tutorials = []
    tutorialIds = []
    budget = maxComponents - len(lectures) - 1

    for index in range(rng.randint(0, max(0, budget))):
        lectureId = rng.choice(lectureIds)
        program, number = lectureId.split()[0], lectureId.split()[1]
        kind = rng.choice(["TUT", "LAB"])

        if rng.random() < 0.3:
            tutorialId = f"{program} {number} {kind} 0{index + 1}"
        else:
            tutorialId = f"{lectureId} {kind} 0{index + 1}"

        if tutorialId in tutorialIds:
            continue

        tutorialIds.append(tutorialId)
        tutorials.append((tutorialId, rng.random() < 0.2))

    allIds = lectureIds + tutorialIds
    allSlots = []

    for slot in lectureSlots:
        allSlots.append(slot)

    for slot in tutorialSlots:
        allSlots.append(slot)

    notCompatible = []

    for index in range(rng.randint(0, 2)):
        if len(allIds) < 2:
            break

        first, second = rng.sample(allIds, 2)
        notCompatible.append((first, second))

    unwanted = []

    for index in range(rng.randint(0, 2)):
        componentId = rng.choice(allIds)
        day, time = rng.choice(allSlots)[0:2]
        unwanted.append((componentId, day, time))

    preferences = []

    for index in range(rng.randint(0, 3)):
        componentId = rng.choice(allIds)
        day, time = rng.choice(allSlots)[0:2]
        preferences.append((day, time, componentId, rng.randint(0, 10)))

    pairs = []

    for index in range(rng.randint(0, 2)):
        if len(allIds) < 2:
            break

        first, second = rng.sample(allIds, 2)
        pairs.append((first, second))

    partial = []

    if rng.random() < 0.3:
        componentId = rng.choice(allIds)

        if componentId in lectureIds:
            day, time = rng.choice(lectureSlots)[0:2]
        else:
            day, time = rng.choice(tutorialSlots)[0:2]

        partial.append((componentId, day, time))

    return {
        "lectureSlots": lectureSlots,
        "tutorialSlots": tutorialSlots,
        "lectures": lectures,
        "tutorials": tutorials,
        "notCompatible": notCompatible,
        "unwanted": unwanted,
        "preferences": preferences,
        "pairs": pairs,
        "partial": partial,
    }


def randomArgs(rng):
    args = []

    for index in range(4):
        args.append(rng.randint(0, 3))

    for index in range(4):
        args.append(rng.randint(0, 10))

    return args
