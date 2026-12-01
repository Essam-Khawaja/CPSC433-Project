"""What the program prints: the Eval-value line, then one line per class, in the right order.

The instructions want lectures in alphabetical order, each followed by its own tutorials
(also alphabetical), printed as "ID : DAY, TIME" using the day and time from the input file.
"""

import unittest

from helpers import buildInput, runProgram

oneLecture = ["CPSC 231 LEC 01, false"]


class OutputTest(unittest.TestCase):
    def testFirstLineIsTheScore(self):
        run = runProgram(buildInput(lectureSlots=["MO, 8:00, 1, 3, 0"], lectures=oneLecture))
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.stdout.splitlines()[0], "Eval-value: 20")

    def testEachLineLooksRight(self):
        run = runProgram(buildInput(
            lectureSlots=["TU, 9:30, 1, 0, 0"], tutorialSlots=["FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["CPSC 231 LEC 01 TUT 01, false"]))
        self.assertEqual(run.stdout.splitlines(), [
            "Eval-value: 0",
            "CPSC 231 LEC 01 : TU, 9:30",
            "CPSC 231 LEC 01 TUT 01 : FR, 10:00",
        ])

    def testNoBlankOrExtraLines(self):
        run = runProgram(buildInput(lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=oneLecture))
        self.assertEqual(run.stdout, "Eval-value: 0\nCPSC 231 LEC 01 : MO, 8:00\n")

    def testOrderingLecturesThenTheirTutorials(self):
        # Listed in a scrambled order on purpose
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 5, 0, 0"],
            tutorialSlots=["FR, 10:00, 9, 0, 0", "TU, 18:00, 1, 0, 0"],
            lectures=["SENG 300 LEC 01, false", "CPSC 231 LEC 02, false", "CPSC 231 LEC 01, false",
                      "CPSC 351 LEC 01, false"],
            tutorials=["CPSC 231 LEC 02 TUT 01, false", "SENG 300 LAB 01, false",
                       "CPSC 231 TUT 05, false", "CPSC 231 LEC 01 TUT 02, false",
                       "CPSC 231 LEC 01 TUT 01, false", "CPSC 999 LEC 01 TUT 01, false"]))
        self.assertEqual(run.returncode, 0, msg=run.describe())

        printedIds = []

        for componentId, day, time in run.rows:
            printedIds.append(componentId)

        self.assertEqual(printedIds, [
            "CPSC 231 LEC 01",
            "CPSC 231 LEC 01 TUT 01",
            "CPSC 231 LEC 01 TUT 02",
            "CPSC 231 LEC 02",
            "CPSC 231 LEC 02 TUT 01",
            "CPSC 231 TUT 05",            # shared by every section, so once after the last one
            "CPSC 351 LEC 01",
            "SENG 300 LEC 01",
            "SENG 300 LAB 01",
            "CPSC 851 TUT 01",            # bookings and orphans (no lecture) go at the end
            "CPSC 999 LEC 01 TUT 01",
        ])

    def testEveryClassPrintedExactlyOnce(self):
        lectures = ["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false", "SENG 300 LEC 01, false"]
        tutorials = ["CPSC 231 TUT 01, false", "CPSC 231 LEC 01 TUT 02, false",
                     "SENG 300 TUT 01, false"]
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 5, 0, 0"], tutorialSlots=["FR, 10:00, 5, 0, 0"],
            lectures=lectures, tutorials=tutorials))
        self.assertEqual(run.returncode, 0, msg=run.describe())

        printedIds = []

        for componentId, day, time in run.rows:
            printedIds.append(componentId)

        for row in lectures + tutorials:
            componentId = row.split(",")[0]

            with self.subTest(componentId=componentId):
                self.assertEqual(printedIds.count(componentId), 1)

        self.assertEqual(len(printedIds), 6)

    def testTimeIsPrintedTheWayTheInputWroteIt(self):
        # "Output the assigned slot using the days and times that identified it in the input file"
        run = runProgram(buildInput(lectureSlots=["MO, 08:00, 1, 0, 0"], lectures=oneLecture))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "08:00"))

    def testDayIsPrintedInCapitals(self):
        # Our interpretation: days are case-insensitive and always printed as MO/TU/FR
        run = runProgram(buildInput(lectureSlots=["tu, 9:30, 1, 0, 0"], lectures=oneLecture))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("TU", "9:30"))

    def testIdentifiersPrintedWithSingleSpaces(self):
        messyName = ["CPSC   231 LEC  01, false"]
        run = runProgram(buildInput(lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=messyName))
        self.assertIn("CPSC 231 LEC 01", run.placements)

    def testWarningsNeverEndUpInTheTimetable(self):
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"],
            tutorialSlots=["FR, 10:00, 1, 0, 0"], tutorials=["CPSC 999 TUT 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 5"], pairs=["CPSC 231 LEC 01, CPSC 1 LEC 01"]))
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertIn("Warning", run.stderr)

        for line in run.stdout.splitlines()[1:]:
            with self.subTest(line=line):
                self.assertIn(" : ", line)

    def testNothingPrintedWhenThereIsNoTimetable(self):
        run = runProgram(buildInput(lectureSlots=["MO, 8:00, 0, 0, 0"], lectures=oneLecture))
        self.assertEqual(run.returncode, 1)
        self.assertEqual(run.stdout, "")


if __name__ == "__main__":
    unittest.main()
