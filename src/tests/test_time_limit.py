"""Slow tests: the 60 second limit, and how big an input has to get before we hit it.

These take a few minutes on purpose. Our search stops at 55 seconds (leaving room under the
60 second max for reading the file and printing), so anything that hits the limit takes ~55s.

testScalingReport prints a little table to stderr showing, for each size, how long it took,
whether it ran out of time, and whether it still printed a timetable.
"""

import sys
import unittest

from helpers import (largeInput, noTimetableMessage, outOfTimeNoTimetable, outOfTimeWithTimetable,
                     runProgram)
from reference_solver import RefProblem, instanceFromText

timeLimit = 60

# (number of courses, lecture rooms per slot, tutorial rooms per slot)
# Rooms grow with the size so every input has plenty of space (none of them are impossible)
scalingSizes = [
    (10, 8, 10),
    (25, 8, 10),
    (50, 10, 15),
    (100, 20, 30),
    (150, 30, 45),
    (200, 40, 60),
    (300, 60, 90),
]


def checkPrintedTimetable(testCase, inputText, run, args):
    """The printed timetable has to follow every hard rule, list every class exactly once,
    and print the score that timetable really has. Checked with the reference solver."""
    reference = RefProblem(instanceFromText(inputText))
    placements = reference.placementsFromRun(run)
    testCase.assertIsNotNone(placements, msg="printed a class or slot that doesn't exist")
    testCase.assertEqual(len(run.rows), len(reference.components), msg="wrong number of lines")
    testCase.assertEqual(reference.violations(placements), [])
    testCase.assertEqual(run.score, reference.score(placements, args))


class TimeLimitTest(unittest.TestCase):
    def testImpossibleInputStopsInTime(self):
        # 22+ lectures at the 500 level can never all avoid each other with only 21 lecture times.
        # The OR-tree alone would try a huge number of orders and run into the time limit, but
        # the counting check before the search (findCapacityProblem) spots it right away
        run = runProgram(largeInput(40, fiveHundreds=22))
        self.assertEqual(run.returncode, 1, msg=run.describe())
        self.assertIn(noTimetableMessage, run.stderr)
        self.assertEqual(run.stdout, "")
        self.assertLess(run.elapsed, timeLimit)

    def testLargeSolvableInputStillPrintsAValidTimetable(self):
        inputText = largeInput(40)
        args = [1, 1, 1, 1, 10, 10, 10, 10]
        run = runProgram(inputText, args=args)
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertLess(run.elapsed, timeLimit)
        checkPrintedTimetable(self, inputText, run, args)

    def testScalingReport(self):
        args = [1, 1, 1, 1, 10, 10, 10, 10]
        report = []

        for courseCount, lectureRooms, tutorialRooms in scalingSizes:
            inputText = largeInput(courseCount, lectureRooms=lectureRooms,
                                   tutorialRooms=tutorialRooms)
            classCount = len(RefProblem(instanceFromText(inputText)).components)
            run = runProgram(inputText, args=args)

            ranOutOfTime = outOfTimeWithTimetable in run.stderr

            if outOfTimeNoTimetable in run.stderr:
                ranOutOfTime = True

            report.append((courseCount, classCount, run.elapsed, ranOutOfTime, run.returncode,
                           run.score))

            with self.subTest(courses=courseCount, classes=classCount):
                self.assertLess(run.elapsed, timeLimit)

                # Every one of these has lots of room, so not printing a timetable is a bug,
                # even if it's because we ran out of time
                self.assertEqual(run.returncode, 0,
                                 msg=f"no timetable for an easy input with {classCount} classes")
                checkPrintedTimetable(self, inputText, run, args)

        lines = ["", "Scaling report (55 second search limit)",
                 "courses  classes  seconds  out of time?  timetable?  score"]

        for courseCount, classCount, elapsed, ranOutOfTime, returncode, score in report:
            printedTimetable = "no"

            if returncode == 0:
                printedTimetable = "yes"

            outOfTime = "no"

            if ranOutOfTime:
                outOfTime = "YES"

            lines.append(f"{courseCount:>7}  {classCount:>7}  {elapsed:>7.1f}  {outOfTime:>12}  "
                         f"{printedTimetable:>10}  {score}")

        print("\n".join(lines), file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
