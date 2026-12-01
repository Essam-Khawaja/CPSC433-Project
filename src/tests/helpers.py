"""Shared stuff for the test files: build tiny input files, run the real program, read its output.

Every end-to-end test goes through runProgram, so the program gets run exactly like the
instructor would run it (python3 src/main.py inputFile + 8 numbers).
"""

import random
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

testsFolder = Path(__file__).resolve().parent
srcFolder = testsFolder.parent
projectRoot = srcFolder.parent
mainScript = srcFolder / "main.py"
fixturesFolder = testsFolder / "fixtures"

# wMinFilled wPref wPair wSecDiff penLectureMin penTutorialMin penNotPaired penSection
defaultArgs = ["1", "1", "1", "1", "10", "10", "10", "10"]

# What the program says for each kind of ending, so the tests don't repeat the strings
noTimetableMessage = "No feasible timetable exists."
outOfTimeNoTimetable = "Ran out of time before finding a valid timetable."
outOfTimeWithTimetable = "Ran out of time; returning the best timetable found."


def buildInput(name="Test", lectureSlots=(), tutorialSlots=(), lectures=(), tutorials=(),
               notCompatible=(), unwanted=(), preferences=(), pairs=(), partial=()):
    # Each argument is a list of rows, written exactly like in the input file
    sections = (
        ("Lecture slots:", lectureSlots),
        ("Tutorial slots:", tutorialSlots),
        ("Lectures:", lectures),
        ("Tutorials:", tutorials),
        ("Not compatible:", notCompatible),
        ("Unwanted:", unwanted),
        ("Preferences:", preferences),
        ("Pair:", pairs),
        ("Partial assignments:", partial),
    )

    lines = ["Name:", name]

    for header, rows in sections:
        lines.append("")
        lines.append(header)

        for row in rows:
            lines.append(row)

    return "\n".join(lines) + "\n"


class ProgramRun:
    """Everything one run of the program gave back, already picked apart."""

    def __init__(self, completed, elapsed):
        self.returncode = completed.returncode
        self.stdout = completed.stdout
        self.stderr = completed.stderr
        self.elapsed = elapsed
        self.score = None
        self.rows = []          # (id, day, time) in the order they were printed
        self.placements = {}    # id -> (day, time)
        self.readOutput()

    def readOutput(self):
        lines = self.stdout.splitlines()

        if not lines:
            return

        if not lines[0].startswith("Eval-value:"):
            return

        self.score = int(lines[0].split(":", 1)[1])

        for line in lines[1:]:
            componentId, slotText = line.split(" : ", 1)
            day, time = slotText.split(",", 1)
            row = (componentId.strip(), day.strip(), time.strip())
            self.rows.append(row)
            self.placements[row[0]] = (row[1], row[2])

    def describe(self):
        # Handy for failure messages
        return (
            f"exit {self.returncode} after {self.elapsed:.1f}s\n"
            f"--- stdout ---\n{self.stdout}\n--- stderr ---\n{self.stderr}"
        )


def runFile(path, args=None, timeout=120):
    if args is None:
        args = defaultArgs

    command = [sys.executable, "-B", str(mainScript), str(path)]

    for value in args:
        command.append(str(value))

    start = perf_counter()
    completed = subprocess.run(
        command, cwd=projectRoot, capture_output=True, text=True, timeout=timeout
    )
    return ProgramRun(completed, perf_counter() - start)


def runProgram(inputText, args=None, timeout=120, encoding="utf-8", newline=None):
    # Write the input to a temporary file, run the program on it, then clean up
    with TemporaryDirectory() as folder:
        path = Path(folder) / "input.txt"

        with open(path, "w", encoding=encoding, newline=newline) as file:
            file.write(inputText)

        return runFile(path, args, timeout)


def timeText(minutes):
    return f"{minutes // 60}:{minutes % 60:02d}"


def allLectureSlotRows(rooms, minimum, alRooms):
    # Every lecture slot the project allows: MO 8:00-20:00 hourly, TU 8:00-18:30 every 90 minutes
    rows = []

    for start in range(480, 1260, 60):
        rows.append(f"MO, {timeText(start)}, {rooms}, {minimum}, {alRooms}")

    for start in range(480, 1200, 90):
        rows.append(f"TU, {timeText(start)}, {rooms}, {minimum}, {alRooms}")

    return rows


def allTutorialSlotRows(rooms, minimum, alRooms):
    # Every tutorial slot: MO and TU 8:00-20:00 hourly, FR 8:00-18:00 every 2 hours
    rows = []

    for start in range(480, 1260, 60):
        rows.append(f"MO, {timeText(start)}, {rooms}, {minimum}, {alRooms}")
        rows.append(f"TU, {timeText(start)}, {rooms}, {minimum}, {alRooms}")

    for start in range(480, 1200, 120):
        rows.append(f"FR, {timeText(start)}, {rooms}, {minimum}, {alRooms}")

    return rows


def largeInput(courseCount, seed=0, lectureRooms=8, tutorialRooms=10, fiveHundreds=3,
               incompatibleCount=None, preferenceCount=None):
    """A big made up (but realistic) input: every slot listed, 1-3 sections per course,
    1-3 tutorials per section, some incompatibilities and preferences.

    fiveHundreds is how many of the courses are 500-level. Those lectures can never overlap,
    and there are only 21 lecture times, so too many of them makes the input impossible.
    """
    rng = random.Random(seed)

    if incompatibleCount is None:
        incompatibleCount = courseCount

    if preferenceCount is None:
        preferenceCount = courseCount

    courseNumbers = rng.sample(range(200, 500), courseCount - fiveHundreds)

    for index in range(fiveHundreds):
        courseNumbers.append(501 + index)

    lectures = []
    tutorials = []
    lectureIds = []

    for number in courseNumbers:
        for section in range(1, rng.randint(1, 3) + 1):
            lectureId = f"CPSC {number} LEC 0{section}"
            lectures.append(f"{lectureId}, false")
            lectureIds.append(lectureId)

            for tutorial in range(1, rng.randint(1, 3) + 1):
                tutorials.append(f"{lectureId} TUT 0{tutorial}, false")

    notCompatible = []
    seenPairs = []

    while len(notCompatible) < incompatibleCount:
        first, second = rng.sample(lectureIds, 2)

        if (first, second) in seenPairs:
            continue

        seenPairs.append((first, second))
        notCompatible.append(f"{first}, {second}")

    preferences = []

    for index in range(preferenceCount):
        hour = rng.randint(8, 20)
        preferences.append(f"MO, {hour}:00, {rng.choice(lectureIds)}, {rng.randint(1, 10)}")

    return buildInput(
        name=f"Large{courseCount}",
        lectureSlots=allLectureSlotRows(lectureRooms, 2, 2),
        tutorialSlots=allTutorialSlotRows(tutorialRooms, 2, 2),
        lectures=lectures,
        tutorials=tutorials,
        notCompatible=notCompatible,
        preferences=preferences,
    )
