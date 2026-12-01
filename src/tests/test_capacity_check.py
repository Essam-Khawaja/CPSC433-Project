"""The counting check before the search (ConstraintChecker.findCapacityProblem).

Inputs with one class too many used to run the full 55 seconds and then say "ran out of time",
because the OR-tree tries every order of the same doomed placements. These make sure they now
get "No feasible timetable exists." right away, and that inputs that just fit are still solved.
"""

import unittest

from core.constraint_checker import ConstraintChecker
from helpers import buildInput, noTimetableMessage, runProgram
from model.components import Lecture
from model.problem_instance import ProblemInst
from model.slot import Slot

# Way under the 55s limit, so we know the check answered and not the time limit
quick = 5


def lectureRows(count, al="false"):
    return [f"CPSC {200 + index} LEC 01, {al}" for index in range(count)]


class CapacityCheckProgramTest(unittest.TestCase):
    def assertQuicklyInfeasible(self, run, reason):
        self.assertEqual(run.returncode, 1, msg=run.describe())
        self.assertIn(noTimetableMessage, run.stderr)
        self.assertIn(reason, run.stderr)
        self.assertEqual(run.stdout, "")
        self.assertLess(run.elapsed, quick)

    def testOneLectureMoreThanLectureRooms(self):
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 8, 0, 0", "TU, 8:00, 8, 0, 0"],
            lectures=lectureRows(17)))
        self.assertQuicklyInfeasible(run, "Only 16 of 17 lectures")

    def testExactlyFullIsStillSolved(self):
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 8, 0, 0", "TU, 8:00, 8, 0, 0"],
            lectures=lectureRows(16)))
        self.assertEqual(run.returncode, 0, msg=run.describe())

    def testOneTutorialMoreThanTutorialRooms(self):
        run = runProgram(buildInput(
            tutorialSlots=["MO, 8:00, 5, 0, 0", "FR, 10:00, 5, 0, 0"],
            tutorials=[f"CPSC {200 + index} TUT 01, false" for index in range(11)]))
        self.assertQuicklyInfeasible(run, "Only 10 of 11 tutorials")

    def testTooManyActiveLearningLectures(self):
        # Lots of normal rooms, but only 4 active learning ones
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 9, 0, 2", "MO, 9:00, 9, 0, 2"],
            lectures=lectureRows(5, al="true")))
        self.assertQuicklyInfeasible(run, "Only 4 of 5 active learning lectures")

    def testTooManyEveningLectures(self):
        # Plenty of rooms overall, but LEC 9x has to go in the one evening slot
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 9, 0, 0", "MO, 18:00, 2, 0, 0"],
            lectures=[f"CPSC {200 + index} LEC 90, false" for index in range(3)]))
        self.assertQuicklyInfeasible(run, "Only 2 of 3 lectures")

    def testTooMany500LevelLectures(self):
        # Three 500-level lectures can't each get their own slot when there are only two
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 9, 0, 0", "MO, 9:00, 9, 0, 0"],
            lectures=["CPSC 501 LEC 01, false", "CPSC 511 LEC 01, false", "SENG 513 LEC 01, false"]))
        self.assertQuicklyInfeasible(run, "Only 2 of 3 500-level lectures")

    def testCountsTheAutomatic851Booking(self):
        # CPSC 351 adds a CPSC 851 booking that has to go in TU 18:00. That slot has one room,
        # and another tutorial is already fixed there, so the booking is the one too many
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            tutorialSlots=["TU, 18:00, 1, 0, 0", "MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"],
            tutorials=["SENG 300 TUT 01, false"],
            partial=["SENG 300 TUT 01, TU, 18:00"]))
        self.assertQuicklyInfeasible(run, "Only 1 of 2 tutorials")

    def testBrokenInputIsStillAnInputError(self):
        # Too many lectures AND a slot that doesn't exist (MO 8:30). The broken input has to be
        # reported first (exit 2), the counting check only runs on inputs that passed validation
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:30, 1, 0, 0"],
            lectures=lectureRows(3)))
        self.assertEqual(run.returncode, 2, msg=run.describe())
        self.assertNotIn(noTimetableMessage, run.stderr)


class MostThatFitTest(unittest.TestCase):
    def build(self, lectures, slots):
        problem = ProblemInst(
            name="Capacity check", lectures=lectures, tutorials=[], lec_slots=slots, tut_slots=[],
            not_compatible=[], unwanted=[], preferences=[], pairs=[], partial_assignments=[],
        )
        return ConstraintChecker(problem)

    def testBumpsAClassToMakeRoom(self):
        # flexible can use either slot, picky only 9:00. Placing flexible in 9:00 first looks
        # full for picky, so the check has to move flexible over to 10:00 to see that both fit
        flexible = Lecture("CPSC 231 LEC 01", "CPSC", 231, False, "01")
        picky = Lecture("CPSC 233 LEC 01", "CPSC", 233, False, "01")
        nine = Slot("LEC", "MO", "9:00", 1, 0, 0)
        ten = Slot("LEC", "MO", "10:00", 1, 0, 0)
        checker = self.build([flexible, picky], [nine, ten])

        options = {flexible: [nine, ten], picky: [nine]}
        self.assertEqual(checker.mostThatFit([flexible, picky], options, lambda slot: 1), 2)

    def testSolvableProblemIsNotFlagged(self):
        a = Lecture("CPSC 231 LEC 01", "CPSC", 231, False, "01")
        b = Lecture("CPSC 233 LEC 01", "CPSC", 233, False, "01")
        checker = self.build([a, b], [Slot("LEC", "MO", "9:00", 2, 0, 0)])
        self.assertIsNone(checker.findCapacityProblem())


if __name__ == "__main__":
    unittest.main()
