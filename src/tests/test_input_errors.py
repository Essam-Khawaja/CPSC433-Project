"""Broken input files. Each one has to stop with a clear "Input error" (exit 2), never crash."""

import unittest

from helpers import buildInput, runProgram

goodLecture = ["CPSC 231 LEC 01, false"]
goodLectureSlot = ["MO, 8:00, 1, 0, 0"]


class InputErrorTest(unittest.TestCase):
    def assertInputError(self, text, messagePart=None):
        run = runProgram(text)
        self.assertEqual(run.returncode, 2, msg=run.describe())
        self.assertIn("Input error", run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        # Nothing should leak onto the normal output, it's not a timetable
        self.assertEqual(run.stdout, "", msg=run.describe())

        if messagePart is not None:
            self.assertIn(messagePart, run.stderr)

    def slotError(self, lectureSlots=(), tutorialSlots=(), messagePart=None):
        text = buildInput(lectureSlots=lectureSlots, tutorialSlots=tutorialSlots)
        self.assertInputError(text, messagePart)

    # ---- Slot definitions ----

    def testDuplicateLectureSlot(self):
        self.slotError(lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 8:00, 2, 0, 0"],
                       messagePart="Duplicate slot")

    def testDuplicateSlotWrittenDifferently(self):
        # 8:00 and 08:00 are the same time, so it's still a duplicate
        self.slotError(lectureSlots=["MO, 8:00, 1, 0, 0", "mo, 08:00, 1, 0, 0"],
                       messagePart="Duplicate slot")

    def testDuplicateTutorialSlot(self):
        self.slotError(tutorialSlots=["FR, 10:00, 1, 0, 0", "FR, 10:00, 1, 0, 0"],
                       messagePart="Duplicate slot")

    def testSameTimeAsLectureAndTutorialIsFine(self):
        # Not an error! Lecture and tutorial slots are separate pools
        text = buildInput(lectureSlots=["MO, 8:00, 1, 0, 0"], tutorialSlots=["MO, 8:00, 1, 0, 0"])
        run = runProgram(text)
        self.assertEqual(run.returncode, 0, msg=run.describe())

    def testLectureSlotOnWednesday(self):
        self.slotError(lectureSlots=["WE, 8:00, 1, 0, 0"], messagePart="Invalid slot day")

    def testLectureSlotOnFriday(self):
        # Lectures only use MO (MWF) and TU (TR)
        self.slotError(lectureSlots=["FR, 8:00, 1, 0, 0"], messagePart="Invalid slot day")

    def testTutorialSlotOnThursday(self):
        self.slotError(tutorialSlots=["TH, 8:00, 1, 0, 0"], messagePart="Invalid slot day")

    def testLectureMondayOffTheHour(self):
        self.slotError(lectureSlots=["MO, 8:30, 1, 0, 0"], messagePart="Invalid slot start")

    def testLectureMondayTooLate(self):
        self.slotError(lectureSlots=["MO, 21:00, 1, 0, 0"], messagePart="Invalid slot start")

    def testLectureMondayTooEarly(self):
        self.slotError(lectureSlots=["MO, 7:00, 1, 0, 0"], messagePart="Invalid slot start")

    def testLectureTuesdayOnTheHour(self):
        # TU lectures go 8:00, 9:30, 11:00 ... so 9:00 doesn't exist
        self.slotError(lectureSlots=["TU, 9:00, 1, 0, 0"], messagePart="Invalid slot start")

    def testLectureTuesdayAfterLastSlot(self):
        self.slotError(lectureSlots=["TU, 20:00, 1, 0, 0"], messagePart="Invalid slot start")

    def testTutorialTuesdayHalfHour(self):
        self.slotError(tutorialSlots=["TU, 9:30, 1, 0, 0"], messagePart="Invalid slot start")

    def testTutorialFridayOddHour(self):
        self.slotError(tutorialSlots=["FR, 9:00, 1, 0, 0"], messagePart="Invalid slot start")

    def testTutorialFridayTooLate(self):
        self.slotError(tutorialSlots=["FR, 20:00, 1, 0, 0"], messagePart="Invalid slot start")

    def testImpossibleMinute(self):
        self.slotError(lectureSlots=["MO, 8:60, 1, 0, 0"], messagePart="Invalid minute")

    def testImpossibleHour(self):
        self.slotError(lectureSlots=["MO, 24:00, 1, 0, 0"], messagePart="Invalid hour")

    def testTimeWithoutMinutes(self):
        self.slotError(lectureSlots=["MO, 8, 1, 0, 0"], messagePart="Invalid time")

    def testTimeWithSeconds(self):
        self.slotError(lectureSlots=["MO, 8:00:00, 1, 0, 0"], messagePart="Invalid time")

    def testTimeThatIsAWord(self):
        self.slotError(lectureSlots=["MO, noon, 1, 0, 0"])

    def testNegativeTime(self):
        self.slotError(lectureSlots=["MO, -8:00, 1, 0, 0"])

    def testNegativeMaxRooms(self):
        self.slotError(lectureSlots=["MO, 8:00, -1, 0, 0"], messagePart="negative")

    def testNegativeMinRooms(self):
        self.slotError(lectureSlots=["MO, 8:00, 1, -1, 0"], messagePart="negative")

    def testNegativeActiveLearningRooms(self):
        self.slotError(lectureSlots=["MO, 8:00, 1, 0, -1"], messagePart="negative")

    def testMoreActiveLearningRoomsThanRooms(self):
        self.slotError(lectureSlots=["MO, 8:00, 1, 0, 2"], messagePart="exceeds total")

    def testDecimalRoomCount(self):
        self.slotError(lectureSlots=["MO, 8:00, 1.5, 0, 0"])

    def testWordRoomCount(self):
        self.slotError(lectureSlots=["MO, 8:00, two, 0, 0"])

    def testSlotWithTooFewFields(self):
        self.slotError(lectureSlots=["MO, 8:00, 1, 0"], messagePart="expected 5 fields")

    def testSlotWithTooManyFields(self):
        self.slotError(lectureSlots=["MO, 8:00, 1, 0, 0, 0"], messagePart="expected 5 fields")

    def testSlotWithEmptyField(self):
        self.slotError(lectureSlots=["MO, , 1, 0, 0"], messagePart="empty field")

    # ---- Lectures and tutorials ----

    def testDuplicateLecture(self):
        text = buildInput(lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 01, true"])
        self.assertInputError(text, "Duplicate component")

    def testDuplicateLectureWithDifferentSpacing(self):
        text = buildInput(lectures=["CPSC 231 LEC 01, false", "CPSC  231 LEC 01, false"])
        self.assertInputError(text, "Duplicate component")

    def testDuplicateTutorial(self):
        text = buildInput(tutorials=["CPSC 231 TUT 01, false", "CPSC 231 TUT 01, false"])
        self.assertInputError(text, "Duplicate component")

    def testSameNameAsLectureAndTutorial(self):
        text = buildInput(lectures=["CPSC 231 LEC 01, false"], tutorials=["CPSC 231 LEC 01, false"])
        self.assertInputError(text, "Duplicate component")

    def testMisspelledBoolean(self):
        # Used to quietly turn into False, which would drop an active learning requirement
        text = buildInput(lectures=["CPSC 231 LEC 01, tru"])
        self.assertInputError(text, "Expected true or false")

    def testYesInsteadOfTrue(self):
        text = buildInput(tutorials=["CPSC 231 TUT 01, yes"])
        self.assertInputError(text, "Expected true or false")

    def testLectureWithoutSection(self):
        self.assertInputError(buildInput(lectures=["CPSC 231 LEC, false"]))

    def testLectureWithWordCourseNumber(self):
        self.assertInputError(buildInput(lectures=["CPSC ABC LEC 01, false"]))

    def testLectureWithOnlyAProgram(self):
        self.assertInputError(buildInput(lectures=["CPSC, false"]))

    def testTutorialWithoutNumber(self):
        self.assertInputError(buildInput(tutorials=["CPSC 231 LEC 01 TUT, false"]))

    def testMalformedIdentifiers(self):
        for section, identifier in (
            ("lectures", "CPSC 231 BANANA 01"),
            ("lectures", "CPSC 231 LEC first"),
            ("lectures", "CPSC 231 LEC 01 extra"),
            ("tutorials", "CPSC 231 SEM 01"),
            ("tutorials", "CPSC 231 LEC 01 LAB first"),
            ("tutorials", "CPSC 231 TUT 01 extra"),
        ):
            with self.subTest(identifier=identifier):
                self.assertInputError(buildInput(**{section: [f"{identifier}, false"]}))

    def testLectureMissingBoolean(self):
        self.assertInputError(buildInput(lectures=["CPSC 231 LEC 01"]), "expected 2 fields")

    # ---- Other sections ----

    def testNotCompatibleWithOneName(self):
        text = buildInput(lectures=goodLecture, notCompatible=["CPSC 231 LEC 01"])
        self.assertInputError(text, "expected 2 fields")

    def testSelfIncompatibility(self):
        # Nothing can avoid overlapping itself
        text = buildInput(lectureSlots=goodLectureSlot, lectures=goodLecture,
                          notCompatible=["CPSC 231 LEC 01, CPSC 231 LEC 01"])
        self.assertInputError(text, "incompatible with itself")

    def testUnwantedWithMissingTime(self):
        text = buildInput(lectureSlots=goodLectureSlot, lectures=goodLecture,
                          unwanted=["CPSC 231 LEC 01, MO"])
        self.assertInputError(text, "expected 3 fields")

    def testPreferenceValueIsAWord(self):
        text = buildInput(lectureSlots=goodLectureSlot, lectures=goodLecture,
                          preferences=["MO, 8:00, CPSC 231 LEC 01, ten"])
        self.assertInputError(text)

    def testNegativePreferenceValue(self):
        text = buildInput(lectureSlots=goodLectureSlot, lectures=goodLecture,
                          preferences=["MO, 8:00, CPSC 231 LEC 01, -5"])
        self.assertInputError(text, "Negative preference")

    def testPartialAssignmentLectureToTutorialSlot(self):
        # The instructions say this one has to stop with an error
        text = buildInput(lectureSlots=goodLectureSlot, tutorialSlots=["FR, 10:00, 1, 0, 0"],
                          lectures=goodLecture, partial=["CPSC 231 LEC 01, FR, 10:00"])
        self.assertInputError(text, "Unknown slot")

    def testPartialAssignmentTutorialToLectureOnlySlot(self):
        text = buildInput(lectureSlots=["TU, 9:30, 1, 0, 0"], tutorialSlots=["FR, 10:00, 1, 0, 0"],
                          tutorials=["CPSC 231 TUT 01, false"],
                          partial=["CPSC 231 TUT 01, TU, 9:30"])
        self.assertInputError(text, "Unknown slot")

    def testPartialAssignmentToUnlistedSlot(self):
        # Our interpretation: a fixed slot that isn't in the file is an input error
        text = buildInput(lectureSlots=goodLectureSlot, lectures=goodLecture,
                          partial=["CPSC 231 LEC 01, MO, 9:00"])
        self.assertInputError(text, "Unknown slot")

    # ---- File structure ----

    def testUnknownHeader(self):
        text = buildInput(lectures=goodLecture).replace("Pair:", "Pairs:")
        self.assertInputError(text, "unknown section")

    def testDataBeforeAnyHeader(self):
        self.assertInputError("CPSC 231 LEC 01, false\n" + buildInput())


if __name__ == "__main__":
    unittest.main()
