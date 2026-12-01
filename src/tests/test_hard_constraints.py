"""Every hard rule from the proposal (C1-C12), right at the edge where it flips from ok to broken.

Each test runs the real program. "Feasible" means it has to print a timetable (exit 0),
"infeasible" means it has to say no timetable exists (exit 1). The special 851/913 bookings
(C13) have their own file, test_special_bookings.py.
"""

import unittest

from helpers import buildInput, noTimetableMessage, runProgram


class HardConstraintTest(unittest.TestCase):
    def solve(self, **rows):
        return runProgram(buildInput(**rows))

    def assertFeasible(self, run):
        self.assertEqual(run.returncode, 0, msg=run.describe())
        return run

    def assertInfeasible(self, run):
        self.assertEqual(run.returncode, 1, msg=run.describe())
        self.assertIn(noTimetableMessage, run.stderr)
        self.assertEqual(run.stdout, "")

    # ---- C1: lecture rooms ----

    def testLectureSlotExactlyFull(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"]))

    def testLectureSlotOneOverFull(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false",
                      "DATA 201 LEC 01, false"]))

    def testLectureSlotWithZeroRooms(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 0, 0, 0"], lectures=["CPSC 231 LEC 01, false"]))

    def testCapacityForcesSplit(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"]))
        self.assertNotEqual(run.placements["CPSC 231 LEC 01"], run.placements["SENG 300 LEC 01"])

    # ---- C2: tutorial rooms ----

    def testTutorialSlotExactlyFull(self):
        self.assertFeasible(self.solve(
            tutorialSlots=["FR, 10:00, 2, 0, 0"],
            tutorials=["CPSC 231 TUT 01, false", "SENG 300 TUT 01, false"]))

    def testTutorialSlotOneOverFull(self):
        self.assertInfeasible(self.solve(
            tutorialSlots=["FR, 10:00, 2, 0, 0"],
            tutorials=["CPSC 231 TUT 01, false", "SENG 300 TUT 01, false",
                       "DATA 201 TUT 01, false"]))

    def testLecturesAndTutorialsHaveSeparateRooms(self):
        # MO 8:00 has 1 lecture room and 1 tutorial room, they don't share
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["MO, 8:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"]))

    # ---- C3 / C4 / C5: active learning ----

    def testActiveLearningLecturesExactlyFull(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 3, 0, 2"],
            lectures=["CPSC 231 LEC 01, true", "SENG 300 LEC 01, true"]))

    def testActiveLearningLecturesOneOver(self):
        # Plenty of normal rooms, but only one AL room
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 3, 0, 1"],
            lectures=["CPSC 231 LEC 01, true", "SENG 300 LEC 01, true"]))

    def testActiveLearningAlsoUsesUpNormalRooms(self):
        # 1 room total (which is also the AL room): AL lecture + normal lecture can't both fit
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 1"],
            lectures=["CPSC 231 LEC 01, true", "SENG 300 LEC 01, false"]))

    def testNormalLecturesCanUseActiveLearningRooms(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 2"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"]))

    def testActiveLearningLectureNeedsAnAlSlot(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 5, 0, 0"], lectures=["CPSC 231 LEC 01, true"]))

    def testActiveLearningLecturePicksTheAlSlot(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 5, 0, 0", "MO, 9:00, 1, 0, 1"],
            lectures=["CPSC 231 LEC 01, true"]))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "9:00"))

    def testActiveLearningTutorialsOneOver(self):
        self.assertInfeasible(self.solve(
            tutorialSlots=["FR, 10:00, 3, 0, 1"],
            tutorials=["CPSC 231 TUT 01, true", "SENG 300 TUT 01, true"]))

    def testActiveLearningTutorialNeedsAnAlSlot(self):
        self.assertInfeasible(self.solve(
            tutorialSlots=["FR, 10:00, 3, 0, 0"], tutorials=["CPSC 231 TUT 01, true"]))

    # ---- C6: tutorials vs their own lecture ----

    def testTutorialCantOverlapItsLecture(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["MO, 8:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["CPSC 231 LEC 01 TUT 01, false"]))

    def testTutorialCantPartlyOverlapItsTuesdayLecture(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["TU, 9:30, 1, 0, 0"], tutorialSlots=["TU, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["CPSC 231 LEC 01 TUT 01, false"]))

    def testFridayLabCantOverlapMondayLectureOnFriday(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 9:00, 1, 0, 0"], tutorialSlots=["FR, 8:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["CPSC 231 LEC 01 LAB 01, false"]))

    def testBackToBackTutorialIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["CPSC 231 LEC 01 TUT 01, false"]))

    def testTutorialCanOverlapAnotherSectionsLecture(self):
        # LEC 02's tutorial only has MO 8:00, which is LEC 01's time. That's fine,
        # it only has to dodge its own lecture (LEC 02 at MO 9:00)
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            tutorialSlots=["MO, 8:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false"],
            tutorials=["CPSC 231 LEC 02 TUT 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00", "CPSC 231 LEC 02, MO, 9:00"]))

    def testSharedTutorialCantOverlapAnySection(self):
        # CPSC 231 TUT 01 (no LEC) belongs to every section
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            tutorialSlots=["MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false"],
            tutorials=["CPSC 231 TUT 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00", "CPSC 231 LEC 02, MO, 9:00"]))

    def testTutorialOfOtherCourseCanShareTime(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["MO, 8:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"]))

    # ---- C7: not compatible ----

    def testIncompatibleLecturesCantShare(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            notCompatible=["CPSC 231 LEC 01, SENG 300 LEC 01"]))

    def testIncompatibleListedTheOtherWayAround(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            notCompatible=["SENG 300 LEC 01, CPSC 231 LEC 01"]))

    def testIncompatibleLectureAndTutorialPartialOverlap(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["TU, 9:30, 1, 0, 0"], tutorialSlots=["TU, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"],
            notCompatible=["CPSC 231 LEC 01, SENG 300 TUT 01"]))

    def testIncompatibleTutorials(self):
        self.assertInfeasible(self.solve(
            tutorialSlots=["FR, 10:00, 2, 0, 0"],
            tutorials=["CPSC 231 TUT 01, false", "SENG 300 TUT 01, false"],
            notCompatible=["CPSC 231 TUT 01, SENG 300 TUT 01"]))

    def testIncompatibleButBackToBackIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"],
            notCompatible=["CPSC 231 LEC 01, SENG 300 TUT 01"]))

    def testIncompatibleListedTwiceIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            notCompatible=["CPSC 231 LEC 01, SENG 300 LEC 01", "SENG 300 LEC 01, CPSC 231 LEC 01"]))

    # ---- C8: partial assignments ----

    def testPartialAssignmentBeatsPreference(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 50"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "8:00"))
        self.assertEqual(run.score, 50)

    def testSamePartialAssignmentTwiceIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00", "CPSC 231 LEC 01, MO, 8:00"]))

    def testTwoDifferentPartialAssignments(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00", "CPSC 231 LEC 01, MO, 9:00"]))

    def testPartialAssignmentToUnwantedSlot(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            unwanted=["CPSC 231 LEC 01, MO, 8:00"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]))

    def testPartialAssignmentsOverfillASlot(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00", "SENG 300 LEC 01, MO, 8:00"]))

    def testPartialAssignmentToZeroRoomSlot(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 0, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]))

    # ---- C9: unwanted ----

    def testUnwantedOnlySlot(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"],
            unwanted=["CPSC 231 LEC 01, MO, 8:00"]))

    def testUnwantedBeatsPreference(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            unwanted=["CPSC 231 LEC 01, MO, 8:00"],
            preferences=["MO, 8:00, CPSC 231 LEC 01, 99"]))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "9:00"))

    def testUnwantedOnlyAffectsThatClass(self):
        # SENG 300 TUT 01 doesn't want MO 8:00, but CPSC 231 LEC 01 can still have it
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=["MO, 8:00, 1, 0, 0", "FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"],
            unwanted=["SENG 300 TUT 01, MO, 8:00"]))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "8:00"))
        self.assertEqual(run.placements["SENG 300 TUT 01"], ("FR", "10:00"))

    # ---- C10: evening sections (LEC 9x) start at 18:00 or later ----

    def eveningLecture(self, slotRow):
        return self.solve(lectureSlots=[slotRow], lectures=["CPSC 231 LEC 91, false"])

    def testEveningLectureAt1700IsTooEarly(self):
        self.assertInfeasible(self.eveningLecture("MO, 17:00, 1, 0, 0"))

    def testEveningLectureAt1800IsFine(self):
        self.assertFeasible(self.eveningLecture("MO, 18:00, 1, 0, 0"))

    def testEveningLectureAt2000IsFine(self):
        self.assertFeasible(self.eveningLecture("MO, 20:00, 1, 0, 0"))

    def testEveningTuesdayLectureAt1700IsTooEarly(self):
        # 17:00-18:30 starts before 18:00, so it's not an evening slot
        self.assertInfeasible(self.eveningLecture("TU, 17:00, 1, 0, 0"))

    def testEveningTuesdayLectureAt1830IsFine(self):
        self.assertFeasible(self.eveningLecture("TU, 18:30, 1, 0, 0"))

    def testSectionNineAloneIsEvening(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["CPSC 231 LEC 9, false"]))

    def testSectionZeroNineIsNotEvening(self):
        # "LEC 09" doesn't start with 9, so daytime is fine
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["CPSC 231 LEC 09, false"]))

    def testEveningSectionsTutorialAt1700IsTooEarly(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["TU, 18:30, 1, 0, 0"], tutorialSlots=["MO, 17:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 91, false"], tutorials=["CPSC 231 LEC 91 TUT 01, false"]))

    def testEveningSectionsTutorialAt1800IsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["TU, 18:30, 1, 0, 0"], tutorialSlots=["MO, 18:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 91, false"], tutorials=["CPSC 231 LEC 91 TUT 01, false"]))

    def testSharedTutorialIsNotEveningJustBecauseOfAnEveningSection(self):
        # CPSC 231 TUT 01 has no LEC number, so it's allowed during the day
        self.assertFeasible(self.solve(
            lectureSlots=["TU, 18:30, 1, 0, 0"], tutorialSlots=["MO, 8:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 91, false"], tutorials=["CPSC 231 TUT 01, false"]))

    def testDaytimeSectionCanUseEveningSlot(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 19:00, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"]))

    # ---- C11: 500-level lectures never overlap ----

    def fiveHundreds(self, firstId, secondId):
        return self.solve(lectureSlots=["MO, 8:00, 2, 0, 0"],
                          lectures=[f"{firstId}, false", f"{secondId}, false"])

    def testTwo500LevelLecturesCantShare(self):
        self.assertInfeasible(self.fiveHundreds("CPSC 501 LEC 01", "CPSC 513 LEC 01"))

    def testDifferentPrograms500LevelCantShare(self):
        self.assertInfeasible(self.fiveHundreds("CPSC 501 LEC 01", "DATA 599 LEC 01"))

    def testSections500LevelCantShare(self):
        self.assertInfeasible(self.fiveHundreds("CPSC 501 LEC 01", "CPSC 501 LEC 02"))

    def test499And500CanShare(self):
        self.assertFeasible(self.fiveHundreds("CPSC 499 LEC 01", "CPSC 500 LEC 01"))

    def test600And599CanShare(self):
        self.assertFeasible(self.fiveHundreds("CPSC 600 LEC 01", "CPSC 599 LEC 01"))

    def test500LevelTutorialsCanShare(self):
        # Only lectures count for this rule
        self.assertFeasible(self.solve(
            tutorialSlots=["FR, 10:00, 2, 0, 0"],
            tutorials=["CPSC 501 TUT 01, false", "CPSC 513 TUT 01, false"]))

    def test500LevelLecturesBackToBackAreFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 501 LEC 01, false", "CPSC 513 LEC 01, false"]))

    def test500LevelMwfAndTuesdayDontClash(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0", "TU, 8:00, 1, 0, 0"],
            lectures=["CPSC 501 LEC 01, false", "CPSC 513 LEC 01, false"]))

    # ---- C12: no lectures TU 11:00-12:30 (department meeting) ----

    def testNoLectureDuringDepartmentMeeting(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["TU, 11:00, 5, 0, 0"], lectures=["CPSC 231 LEC 01, false"]))

    def testTutorialDuringDepartmentMeetingIsFine(self):
        self.assertFeasible(self.solve(
            tutorialSlots=["TU, 11:00, 1, 0, 0"], tutorials=["CPSC 231 TUT 01, false"]))

    def testLectureRightBeforeMeetingIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["TU, 9:30, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"]))

    def testLectureRightAfterMeetingIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["TU, 12:30, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"]))

    def testMondayElevenIsFine(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 11:00, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"]))

    def testMeetingSlotListedButSkipped(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["TU, 11:00, 5, 0, 0", "TU, 12:30, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"]))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("TU", "12:30"))


if __name__ == "__main__":
    unittest.main()
