"""

Input parsing

The File Format is:

Name:
Example-name
Lecture slots:
Day, Start time, lecturemax, lecturemin, allecturemax
Tutorial slots:
Day, Start time, tutorialmax, tutorialmin, altutorialmax
Lectures:
Lecture Identifier, alrequired
Tutorials:
Tutorial Identifier, alrequired
Not compatible:
Lecture Identifier, Lecture Identifier
Lecture Identifier, Tutorial Identifier
Tutorial Identifier, Tutorial Identifier
Unwanted:
Lecture Identifier, Slot day, Slot time
Tutorial Identifier, Slot day, Slot time
Preferences:
Slot day, Slot time, Lecture Identifier, Preference value
Slot day, Slot time, Tutorial Identifier, Preference value
Pair:
Lecture Identifier, Lecture Identifier
Lecture Identifier, Tutorial Identifier
Tutorial Identifier, Tutorial Identifier
Partial assignments:
Lecture Identifier, Slot day, Slot time
Tutorial Identifier, Slot day, Slot time

"""
import re
import sys

from model.components import Lecture, Tutorial
from model.slot import Slot


def cleanName(name: str) -> str:
    # "CPSC  231 LEC 01" -> "CPSC 231 LEC 01"
    return " ".join(name.split())


def toMinutes(time: str) -> int:
    # "9:30" -> 570
    parts = time.split(":")

    # Nonstop validation cause you never know what the inputs gonna look like :(
    if len(parts) != 2:
        raise ValueError(f"Invalid time: '{time}'")

    hourText = parts[0].strip()
    minuteText = parts[1].strip()

    if not hourText.isdecimal():
        raise ValueError(f"Invalid hour: '{time}'")

    if not minuteText.isdecimal():
        raise ValueError(f"Invalid minute: '{time}'")

    hours = int(hourText)
    minutes = int(minuteText)

    if hours > 23:
        raise ValueError(f"Invalid hour: '{time}'")

    if minutes > 59:
        raise ValueError(f"Invalid minute: '{time}'")

    return hours * 60 + minutes


def parseBoolean(value: str) -> bool:
    # Makes sure that mistypes like 'tru' or 'fal' don't just up and break the program. Lowk idk if we need this as a function but might as well
    normalizedValue = value.strip().lower()

    if normalizedValue == "true":
        return True

    if normalizedValue == "false":
        return False

    raise ValueError(f"Expected true or false, got '{value}'")


def parseSlot(kind: str, fields):
    # Makes a slot, but before it checks if there is anything wrong with the input
    day = fields[0].upper()
    startTime = fields[1]
    startMinutes = toMinutes(startTime)

    maxCapacity = int(fields[2])
    minDesired = int(fields[3])
    alMaxCapacity = int(fields[4])

    # These are the permitted start times in the problem desc
    permittedStarts = {
        ("LEC", "MO"): range(480, 1260, 60),
        ("LEC", "TU"): range(480, 1200, 90),
        ("TUT", "MO"): range(480, 1260, 60),
        ("TUT", "TU"): range(480, 1260, 60),
        ("TUT", "FR"): range(480, 1200, 120),
    }

    slotPattern = permittedStarts.get((kind, day))

    if slotPattern is None:
        raise ValueError(f"Invalid slot day: {kind}, {day}")

    if startMinutes not in slotPattern:
        raise ValueError(f"Invalid slot start: {kind}, {day}, {startTime}")

    if maxCapacity < 0:
        raise ValueError("Maximum capacity cannot be negative")

    if minDesired < 0:
        raise ValueError("Desired minimum cannot be negative")

    if alMaxCapacity < 0:
        raise ValueError("Active-learning capacity cannot be negative")

    if alMaxCapacity > maxCapacity:
        raise ValueError("Active-learning capacity exceeds total capacity")

    # Minimum occupancy is a soft target and may exceed maximum capacity.
    # TU 11:00 is a recognised lecture slot; placement there is forbidden
    # separately by the constraint checker.
    return Slot(
        kind,
        day,
        startTime,
        maxCapacity,
        minDesired,
        alMaxCapacity,
    )


def warnSkipped(section: str, fields, error) -> None:
    # Give a heads up instead of crashing, so the rest of the timetable still gets made
    print(f"Warning: ignored {section} line {fields}: {error}", file=sys.stderr)


def readInput(filePath: str) -> dict:

    data = {
        "name": "",
        "lecture slots": [],   # Slot obj list
        "tutorial slots": [],   # Slot obj list
        "lectures": [],   # Lec obj lists
        "tutorials": [],  # tut obj lists
        "not compatible": [],    # list of (comp, comp)
        "unwanted": [],   # list of (comp, slot)
        "preferences": [],    # list of (comp, slot, penaltyInt)
        "pair": [],  # list of (comp, comp)
        "partial assignments": [], # list of (comp, slot)
    }

    fieldCounts = {
        "lecture slots": 5,
        "tutorial slots": 5,
        "lectures": 2,
        "tutorials": 2,
        "not compatible": 2,
        "unwanted": 3,
        "preferences": 4,
        "pair": 2,
        "partial assignments": 3,
    }

    # Lookups used to turn names in later sections into objects
    # Reject duplicate IDs before any search can use these lookups.
    components = {}   # "CPSC 231 LEC 01" -> Lecture/Tutorial
    lecSlots = {}     # ("MO", 480) -> Slot
    tutSlots = {}     # ("MO", 480) -> Slot

    currentSection = None

    # Use utf-8-sig to skip byte-order mark in text files (typically found on Windows/notepad)
    with open(filePath, "r", encoding="utf-8-sig") as file:
        for lineNumber, rawLine in enumerate(file, start=1):
            line = rawLine.strip()

            # Ignore empty lines without ending the loop.
            if not line:
                continue

            # A header changes which section receives subsequent lines.
            if line.endswith(":"):
                header = line[:-1].strip().lower()

                if header not in data:
                    # A name can end in a colon too, like "Example:".
                    if currentSection == "name" and not data["name"]:
                        data["name"] = line
                        continue
                    raise ValueError(f"Line {lineNumber}: unknown section '{line}'")

                currentSection = header
                continue

            if currentSection is None:
                raise ValueError(f"Line {lineNumber}: data appears before a section")

            # Take all the individual fields out of the current line.
            fields = []

            for rawField in line.split(","):
                fields.append(rawField.strip())

            if currentSection != "name":
                expectedCount = fieldCounts[currentSection]

                if len(fields) != expectedCount:
                    raise ValueError(
                        f"Line {lineNumber}: expected {expectedCount} fields "
                        f"under '{currentSection}'"
                    )

                for field in fields:
                    if not field:
                        raise ValueError(f"Line {lineNumber}: empty field")

            if currentSection == "name":
                data["name"] = line

            elif currentSection in ("lecture slots", "tutorial slots"):
                try:
                    if currentSection == "lecture slots":
                        kind = "LEC"
                        slotLookup = lecSlots
                    else:
                        kind = "TUT"
                        slotLookup = tutSlots

                    # Validate definitions before adding them to slot lookups.
                    # Reject duplicate (kind, day, start) slots before overwriting references.
                    # Do not merge capacities; reuse lookup objects for references.
                    slot = parseSlot(kind, fields)
                    slotKey = (slot.day, slot.start)

                    if slotKey in slotLookup:
                        raise ValueError(
                            f"Duplicate slot: {kind}, {slot.day}, {slot.start_time}"
                        )

                    data[currentSection].append(slot)
                    slotLookup[slotKey] = slot
                except (ValueError, IndexError) as error:
                    raise ValueError(f"Line {lineNumber}: {error}") from error

            elif currentSection == "lectures":
                try:
                    componentId = cleanName(fields[0])

                    if componentId in components:
                        raise ValueError(
                            f"Duplicate component identifier: '{componentId}'"
                        )

                    # Check the whole ID so a typo doesn't become a real class.
                    if not re.fullmatch(r"[A-Z]+ [0-9]{3} LEC [0-9]+", componentId):
                        raise ValueError(f"Invalid lecture identifier: '{componentId}'")

                    tokens = componentId.split()
                    program = tokens[0]
                    number = int(tokens[1])
                    alRequired = parseBoolean(fields[1])
                    section = tokens[3]

                    lecture = Lecture(componentId, program, number, alRequired, section)
                    data["lectures"].append(lecture)
                    components[componentId] = lecture
                except (ValueError, IndexError) as error:
                    raise ValueError(f"Line {lineNumber}: {error}") from error

            elif currentSection == "tutorials":
                try:
                    componentId = cleanName(fields[0])

                    if componentId in components:
                        raise ValueError(
                            f"Duplicate component identifier: '{componentId}'"
                        )

                    # Tutorials can name a lecture section, or be shared by the course.
                    if not re.fullmatch(r"[A-Z]+ [0-9]{3} (LEC [0-9]+ )?(TUT|LAB) [0-9]+", componentId):
                        raise ValueError(f"Invalid tutorial identifier: '{componentId}'")

                    tokens = componentId.split()
                    program = tokens[0]
                    number = int(tokens[1])
                    alRequired = parseBoolean(fields[1])

                    if tokens[2] == "LEC":
                        # CPSC 231 LEC 01 TUT 02
                        lecSection = tokens[3]
                        tutNumber = tokens[5]
                    else:
                        # SENG 300 TUT 01
                        lecSection = None
                        tutNumber = tokens[3]

                    tutorial = Tutorial(
                        componentId,
                        program,
                        number,
                        alRequired,
                        lecSection,
                        tutNumber,
                    )
                    data["tutorials"].append(tutorial)
                    components[componentId] = tutorial
                except (ValueError, IndexError) as error:
                    raise ValueError(f"Line {lineNumber}: {error}") from error

            else:
                # Keep the raw fields for now; turned into objects after the whole file is read
                data[currentSection].append(fields)

    # Add missing assessments before looking up names in the rules below.
    # ProblemInst will reuse these objects and add their fixed times and conflicts.
    for sourceNumber, bookingNumber in ((351, 851), (413, 913)):
        if not any(lecture.program == "CPSC" and lecture.number == sourceNumber
                   for lecture in data["lectures"]):
            continue

        if any(tutorial.program == "CPSC" and tutorial.number == bookingNumber
               for tutorial in data["tutorials"]):
            continue

        bookingId = f"CPSC {bookingNumber} TUT 01"
        booking = Tutorial(bookingId, "CPSC", bookingNumber, False, None, "01")
        data["tutorials"].append(booking)
        components[bookingId] = booking

    # Turn the raw name/slot strings into objects

    def findComponent(name: str):
        componentId = cleanName(name)
        component = components.get(componentId)

        if component is None:
            raise ValueError(f"Unknown lecture/tutorial: '{componentId}'")

        return component

    def findSlot(component, day: str, time: str):
        # The same "MO, 8:00" can be a lecture slot or a tutorial slot,
        # so pick based on what the component is.
        if component.is_lecture():
            slots = lecSlots
        else:
            slots = tutSlots

        slotKey = (day.upper(), toMinutes(time))
        slot = slots.get(slotKey)

        if slot is None:
            raise ValueError(f"Unknown slot '{day}, {time}' for {component}")

        return slot

    # Lines about classes we never listed get skipped with a warning, same as preferences
    # A rule about a class we aren't scheduling can't change the timetable anyway
    notCompatible = []
    for fields in data["not compatible"]:
        try:
            firstComponent = findComponent(fields[0])
            secondComponent = findComponent(fields[1])
        except ValueError as error:
            warnSkipped("not compatible", fields, error)
            continue

        notCompatible.append((firstComponent, secondComponent))
    data["not compatible"] = notCompatible

    # Unwanted also skips slots that aren't in the file
    # Missing slots have 0 rooms, so nothing could go there anyway
    unwanted = []
    for fields in data["unwanted"]:
        try:
            component = findComponent(fields[0])
            slot = findSlot(component, fields[1], fields[2])
        except ValueError as error:
            warnSkipped("unwanted", fields, error)
            continue

        unwanted.append((component, slot))
    data["unwanted"] = unwanted

    preferences = []
    # Handle unusable preferences locally
    # 1. Validate a nonnegative integer preference value
    # 2. Resolve the component and its preferred slot
    # 3. For an unknown reference, warn on stderr and skip only that preference
    # Partial assignment slots are the one thing that still stops the program (see below)
    for fields in data["preferences"]:
        # Order here is: day, time, component, value
        value = int(fields[3])

        if value < 0:
            raise ValueError(
                f"Negative preference value for '{fields[2]}': {value}"
            )

        # Unknown optional component references are also skipped with a warning
        try:
            component = findComponent(fields[2])
            slot = findSlot(component, fields[0], fields[1])
        except ValueError as error:
            print(
                f"Warning: ignored preference {fields}: {error}",
                file=sys.stderr,
            )
            continue

        preferences.append((component, slot, value))
    data["preferences"] = preferences

    pairs = []
    for fields in data["pair"]:
        try:
            firstComponent = findComponent(fields[0])
            secondComponent = findComponent(fields[1])
        except ValueError as error:
            warnSkipped("pair", fields, error)
            continue

        pairs.append((firstComponent, secondComponent))
    data["pair"] = pairs

    partialAssignments = []
    for fields in data["partial assignments"]:
        # A class we never listed has nothing to schedule, so just skip it
        try:
            component = findComponent(fields[0])
        except ValueError as error:
            warnSkipped("partial assignment", fields, error)
            continue

        # A bad slot still stops everything though, the instructions say to error out here
        # (like a lecture put in a tutorial-only slot)
        slot = findSlot(component, fields[1], fields[2])
        partialAssignments.append((component, slot))
    data["partial assignments"] = partialAssignments

    return data
