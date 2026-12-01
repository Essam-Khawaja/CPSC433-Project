"""C13: the special CPSC 851 / 913 assessment bookings.

A CPSC 351 lecture means one CPSC 851 booking, a CPSC 413 lecture means one CPSC 913 booking.
Both go in the TU 18:00 tutorial slot (Tue/Thu 18:00-19:00), use up a tutorial room, and can't
overlap anything from their course (lectures, tutorials, labs).
"""

import unittest

from helpers import buildInput, noTimetableMessage, runProgram

eveningTutorial = "TU, 18:00, 2, 0, 0"


class SpecialBookingTest(unittest.TestCase):
    def solve(self, **rows):
        return runProgram(buildInput(**rows))

    def assertFeasible(self, run):
        self.assertEqual(run.returncode, 0, msg=run.describe())
        return run

    def assertInfeasible(self, run):
        self.assertEqual(run.returncode, 1, msg=run.describe())
        self.assertIn(noTimetableMessage, run.stderr)

    def bookingRows(self, run, number):
        rows = []

        for componentId, day, time in run.rows:
            if componentId.startswith(f"CPSC {number} "):
                rows.append((componentId, day, time))

        return rows

    def test351AddsOne851AtTuesday1800(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"]))
        self.assertEqual(self.bookingRows(run, 851), [("CPSC 851 TUT 01", "TU", "18:00")])

    def test413AddsOne913(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 413 LEC 01, false"]))
        self.assertEqual(self.bookingRows(run, 913), [("CPSC 913 TUT 01", "TU", "18:00")])

    def testBothBookingsTogether(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false", "CPSC 413 LEC 01, false"]))
        self.assertEqual(len(self.bookingRows(run, 851)), 1)
        self.assertEqual(len(self.bookingRows(run, 913)), 1)

    def testBothBookingsButOnlyOneRoom(self):
        # Each booking uses a tutorial room, so 1 room isn't enough for both
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"], tutorialSlots=["TU, 18:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false", "CPSC 413 LEC 01, false"]))

    def testBookingSharesRoomsWithNormalTutorials(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["TU, 18:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"]))

    def testSeveralSectionsStillOnlyOneBooking(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 3, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false", "CPSC 351 LEC 02, false",
                      "CPSC 351 LEC 03, false"]))
        self.assertEqual(len(self.bookingRows(run, 851)), 1)

    def testOtherProgram351DoesNotTrigger(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["DATA 351 LEC 01, false"]))
        self.assertEqual(self.bookingRows(run, 851), [])

    def testOnlyA351TutorialDoesNotTrigger(self):
        # It has to be a lecture booking for CPSC 351
        run = self.assertFeasible(self.solve(
            tutorialSlots=["FR, 10:00, 1, 0, 0"], tutorials=["CPSC 351 TUT 01, false"]))
        self.assertEqual(self.bookingRows(run, 851), [])

    def testNoTuesday1800SlotMeansNoTimetable(self):
        # Missing slots have 0 rooms, so the booking has nowhere to go
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"]))

    def testTuesday1800SlotWithZeroRooms(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["TU, 18:00, 0, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"]))

    def testBookingNeverGoesAnywhereElse(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=["MO, 18:00, 5, 0, 0", "TU, 17:00, 5, 0, 0", "TU, 18:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"],
            preferences=["MO, 18:00, CPSC 851 TUT 01, 50"]))
        self.assertEqual(self.bookingRows(run, 851), [("CPSC 851 TUT 01", "TU", "18:00")])

    def testBookingClashesWithTuesday1700Lecture(self):
        # Lecture 17:00-18:30 overlaps the booking at 18:00-19:00
        self.assertInfeasible(self.solve(
            lectureSlots=["TU, 17:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"]))

    def testBookingClashesWithTuesday1830EveningLecture(self):
        # Lecture 18:30-20:00 also overlaps 18:00-19:00
        self.assertInfeasible(self.solve(
            lectureSlots=["TU, 18:30, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 91, false"]))

    def testBookingIsFineWithTuesday1530Lecture(self):
        self.assertFeasible(self.solve(
            lectureSlots=["TU, 15:30, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"]))

    def testBookingIsFineWithMondayEveningLecture(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 18:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"]))

    def testBookingClashesWithItsCoursesTutorial(self):
        # CPSC 351's own tutorial can't sit in TU 18:00 with the 851 booking
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 351 LEC 01 TUT 01, false"]))

    def testCoursesTutorialMovesAwayFromBooking(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=[eveningTutorial, "FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 351 LEC 01 TUT 01, false"]))
        self.assertEqual(run.placements["CPSC 351 LEC 01 TUT 01"], ("FR", "10:00"))

    def testBookingClashesWithItsCoursesSharedLab(self):
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 351 LAB 01, false"]))

    def test851DoesntCareAbout413Stuff(self):
        # First: with a 413 lecture there's also a 913 booking, and 913 DOES clash with
        # CPSC 413's tutorial, so a TU 18:00-only tutorial slot makes it impossible
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 2, 0, 0"], tutorialSlots=["TU, 18:00, 3, 0, 0"],
            lectures=["CPSC 351 LEC 01, false", "CPSC 413 LEC 01, false"],
            tutorials=["CPSC 413 TUT 01, false"]))
        # Then: only CPSC 351, so just the 851 booking, and it doesn't mind CPSC 413 at all
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["TU, 18:00, 3, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 413 TUT 01, false"]))
        self.assertEqual(run.placements["CPSC 413 TUT 01"], ("TU", "18:00"))

    def testOtherCoursesCanShareTuesday1800(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"]))
        self.assertEqual(run.placements["SENG 300 TUT 01"], ("TU", "18:00"))

    def testListedBookingIsReusedNotDoubled(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 851 TUT 01, false"]))
        self.assertEqual(len(self.bookingRows(run, 851)), 1)

    def testListedBookingWithDifferentNameIsReused(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=[eveningTutorial, "MO, 10:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 851 LEC 01 TUT 01, false"]))
        self.assertEqual(self.bookingRows(run, 851), [("CPSC 851 LEC 01 TUT 01", "TU", "18:00")])

    def testInstructorFixesBookingToTuesday1800(self):
        self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 851 TUT 01, false"],
            partial=["CPSC 851 TUT 01, TU, 18:00"]))

    def testInstructorFixesBookingSomewhereElse(self):
        # Two rules that can't both be true, so no timetable
        self.assertInfeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=[eveningTutorial, "MO, 18:00, 1, 0, 0"],
            lectures=["CPSC 351 LEC 01, false"], tutorials=["CPSC 851 TUT 01, false"],
            partial=["CPSC 851 TUT 01, MO, 18:00"]))

    def testBookingFillsTheSlotsMinimum(self):
        # TU 18:00 wants at least 1 tutorial, the booking counts towards that
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["TU, 18:00, 1, 1, 0"],
            lectures=["CPSC 351 LEC 01, false"]))
        self.assertEqual(run.score, 0)

    def testNoBookingWhenNotTriggered(self):
        run = self.assertFeasible(self.solve(
            lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=[eveningTutorial],
            lectures=["CPSC 231 LEC 01, false"]))
        self.assertEqual(self.bookingRows(run, 851), [])
        self.assertEqual(self.bookingRows(run, 913), [])

    def testGeneratedBookingRulesAreNotSkipped(self):
        # Don't list the assessment ourselves; the parser still needs to find it.
        for source, booking in ((351, 851), (413, 913)):
            bookingId = f"CPSC {booking} TUT 01"
            for rules in (
                {"unwanted": [f"{bookingId}, TU, 18:00"]},
                {"partial": [f"{bookingId}, MO, 8:00"]},
                {"notCompatible": [f"{bookingId}, SENG 300 TUT 01"]},
            ):
                with self.subTest(booking=booking, rules=rules):
                    rules["partial"] = rules.get("partial", []) + ["SENG 300 TUT 01, TU, 18:00"]
                    run = self.solve(
                        lectureSlots=["MO, 8:00, 1, 0, 0"],
                        tutorialSlots=[eveningTutorial, "MO, 8:00, 1, 0, 0"],
                        lectures=[f"CPSC {source} LEC 01, false"],
                        tutorials=["SENG 300 TUT 01, false"],
                        **rules)
                    self.assertInfeasible(run)
                    self.assertNotIn("ignored", run.stderr)

    def testGeneratedBookingSoftRulesAreNotSkipped(self):
        for source, booking in ((351, 851), (413, 913)):
            with self.subTest(booking=booking):
                bookingId = f"CPSC {booking} TUT 01"
                run = self.assertFeasible(self.solve(
                    lectureSlots=["MO, 8:00, 1, 0, 0"],
                    tutorialSlots=[eveningTutorial, "MO, 8:00, 1, 0, 0"],
                    lectures=[f"CPSC {source} LEC 01, false"],
                    tutorials=["SENG 300 TUT 01, false"],
                    partial=["SENG 300 TUT 01, MO, 8:00"],
                    preferences=[f"MO, 8:00, {bookingId}, 7"],
                    pairs=[f"{bookingId}, SENG 300 TUT 01"]))
                self.assertEqual(run.score, 17)
                self.assertEqual(len(self.bookingRows(run, booking)), 1)
                self.assertNotIn("ignored", run.stderr)


if __name__ == "__main__":
    unittest.main()
