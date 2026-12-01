"""Soft penalties, each score worked out by hand.

Every class gets pinned down with a partial assignment, so the timetable can only be one thing
and we know exactly what the score has to be. The arguments use different numbers for every
penalty, so if two of them got mixed up the total would come out wrong.

Argument order: wMinFilled wPref wPair wSecDiff penLectureMin penTutorialMin penNotPaired penSection
"""

import unittest

from helpers import buildInput, runProgram

# penLectureMin=7, penTutorialMin=11, penNotPaired=13, penSection=17, all weights 1
plainArgs = [1, 1, 1, 1, 7, 11, 13, 17]


class SoftConstraintTest(unittest.TestCase):
    def score(self, args=None, **rows):
        if args is None:
            args = plainArgs

        run = runProgram(buildInput(**rows), args=args)
        self.assertEqual(run.returncode, 0, msg=run.describe())
        return run.score

    # ---- Minimum room use ----

    def testLectureSlotUnderMinimum(self):
        # min 3, only 1 lecture there: 2 missing x 7 = 14
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 3, 3, 0"], lectures=["CPSC 231 LEC 01, false"]), 14)

    def testEmptySlotWithMinimumStillCounts(self):
        # MO 9:00 is empty but wants 2: 2 x 7 = 14
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 2, 0"],
            lectures=["CPSC 231 LEC 01, false"], partial=["CPSC 231 LEC 01, MO, 8:00"]), 14)

    def testTutorialSlotUsesTutorialPenalty(self):
        # min 2, 1 tutorial: 1 missing x 11 = 11
        self.assertEqual(self.score(
            tutorialSlots=["FR, 10:00, 3, 2, 0"], tutorials=["CPSC 231 TUT 01, false"]), 11)

    def testLectureAndTutorialPenaltiesDontGetMixedUp(self):
        # Lecture slot 2 short (2 x 7 = 14) + tutorial slot 1 short (1 x 11 = 11) = 25
        # (mixed up it would be 2 x 11 + 1 x 7 = 29)
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 3, 3, 0"], tutorialSlots=["FR, 10:00, 3, 2, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"]), 25)

    def testSameTimeLectureAndTutorialSlotsCountedSeparately(self):
        # The lecture fills the MO 8:00 lecture slot, but the MO 8:00 tutorial slot is still
        # empty and wants 1 tutorial: 1 x 11 = 11
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 1, 0"], tutorialSlots=["MO, 8:00, 1, 1, 0"],
            lectures=["CPSC 231 LEC 01, false"]), 11)

    def testMinimumAboveMaximum(self):
        # Can only ever fit 1, but wants 4: 3 x 7 = 21 (not an error, it's a soft target)
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 4, 0"], lectures=["CPSC 231 LEC 01, false"]), 21)

    def testMinimumExactlyMetIsFree(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 2, 2, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"]), 0)

    def testGoingOverMinimumIsFree(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 3, 1, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"]), 0)

    def testMinFilledWeight(self):
        # 2 missing x 7 = 14, weight 3 -> 42
        self.assertEqual(self.score(
            args=[3, 1, 1, 1, 7, 11, 13, 17],
            lectureSlots=["MO, 8:00, 3, 3, 0"], lectures=["CPSC 231 LEC 01, false"]), 42)

    # ---- Preferences ----

    def testMissedPreferencesAddUp(self):
        # Wanted MO 9:00 (5) and TU 9:30 (3), got MO 8:00: 5 + 3 = 8
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0", "TU, 9:30, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 5", "TU, 9:30, CPSC 231 LEC 01, 3"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]), 8)

    def testOnlyTheMissedPreferenceCounts(self):
        # Got MO 9:00, so only the TU 9:30 one is missed: 3
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0", "TU, 9:30, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 5", "TU, 9:30, CPSC 231 LEC 01, 3"],
            partial=["CPSC 231 LEC 01, MO, 9:00"]), 3)

    def testZeroPreferenceDoesNothing(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 0"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]), 0)

    def testSamePreferenceListedTwiceCountsTwice(self):
        # Our interpretation: every line counts. 5 + 5 = 10
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 5", "MO, 9:00, CPSC 231 LEC 01, 5"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]), 10)

    def testTutorialPreference(self):
        self.assertEqual(self.score(
            tutorialSlots=["FR, 10:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            tutorials=["CPSC 231 TUT 01, false"],
            preferences=["MO, 9:00, CPSC 231 TUT 01, 6"],
            partial=["CPSC 231 TUT 01, FR, 10:00"]), 6)

    def testPreferenceWeight(self):
        # 5 missed, weight 4 -> 20
        self.assertEqual(self.score(
            args=[1, 4, 1, 1, 7, 11, 13, 17],
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            preferences=["MO, 9:00, CPSC 231 LEC 01, 5"],
            partial=["CPSC 231 LEC 01, MO, 8:00"]), 20)

    # ---- Pairs ----

    def pairScore(self, firstSlot, secondSlot, args=None, pairRows=None):
        # A lecture (CPSC 231) and an unrelated tutorial (SENG 300), pinned to the given slots
        if pairRows is None:
            pairRows = ["CPSC 231 LEC 01, SENG 300 TUT 01"]

        return self.score(
            args=args,
            lectureSlots=[f"{firstSlot}, 1, 0, 0"], tutorialSlots=[f"{secondSlot}, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"], tutorials=["SENG 300 TUT 01, false"],
            pairs=pairRows)

    def testTwoLecturesInSameSlotArePaired(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            pairs=["CPSC 231 LEC 01, SENG 300 LEC 01"]), 0)

    def testTwoLecturesInDifferentSlotsAreNotPaired(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            pairs=["CPSC 231 LEC 01, SENG 300 LEC 01"]), 13)

    def testLectureAndTutorialSameDayAndStartArePaired(self):
        # Our interpretation (changed from the proposal): same day + same start time counts
        self.assertEqual(self.pairScore("MO, 8:00", "MO, 8:00"), 0)

    def testLectureAndTutorialThatOnlyOverlapAreNotPaired(self):
        # TU 9:30-11:00 and TU 10:00-11:00 overlap, but don't start together
        self.assertEqual(self.pairScore("TU, 9:30", "TU, 10:00"), 13)

    def testSameStartDifferentDayIsNotPaired(self):
        self.assertEqual(self.pairScore("MO, 8:00", "TU, 8:00"), 13)

    def testMondayLectureAndFridayLabAreNotPaired(self):
        # Our interpretation: the MO 10:00 lecture also meets Friday 10:00, but the slots are
        # labelled MO and FR, so they don't count as the same day
        self.assertEqual(self.pairScore("MO, 10:00", "FR, 10:00"), 13)

    def testPairListedTwiceCountsTwice(self):
        # Our interpretation: every line counts, even repeats (also the reversed order)
        rows = ["CPSC 231 LEC 01, SENG 300 TUT 01", "SENG 300 TUT 01, CPSC 231 LEC 01"]
        self.assertEqual(self.pairScore("MO, 8:00", "MO, 9:00", pairRows=rows), 26)

    def testPairWeight(self):
        # 13 x weight 2 = 26
        args = [1, 1, 2, 1, 7, 11, 13, 17]
        self.assertEqual(self.pairScore("MO, 8:00", "MO, 9:00", args=args), 26)

    # ---- Sections of the same course sharing a slot ----

    def testTwoSectionsSameSlot(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false"]), 17)

    def testThreeSectionsSameSlotIsThreePairs(self):
        # 01-02, 01-03, 02-03 = 3 x 17 = 51
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 3, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false",
                      "CPSC 231 LEC 03, false"]), 51)

    def testTwoOfThreeSectionsTogether(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 2, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false", "CPSC 231 LEC 03, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00", "CPSC 231 LEC 02, MO, 8:00",
                     "CPSC 231 LEC 03, MO, 9:00"]), 17)

    def testSectionsInDifferentSlots(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false"]), 0)

    def testSameNumberDifferentProgramIsNotASection(self):
        self.assertEqual(self.score(
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "DATA 231 LEC 01, false"]), 0)

    def testTutorialsOfTheSameCourseDontCount(self):
        self.assertEqual(self.score(
            tutorialSlots=["FR, 10:00, 2, 0, 0"],
            tutorials=["CPSC 231 TUT 01, false", "CPSC 231 TUT 02, false"]), 0)

    def testSectionWeight(self):
        # 17 x weight 3 = 51
        self.assertEqual(self.score(
            args=[1, 1, 1, 3, 7, 11, 13, 17],
            lectureSlots=["MO, 8:00, 2, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false"]), 51)

    # ---- Weights together ----

    # One timetable that breaks every soft rule once:
    #   minimum: MO 9:00 wants 1 lecture, gets 0           -> 1 x 7 = 7
    #   preference: CPSC 231 LEC 01 wanted MO 9:00 (5)     -> 5
    #   pair: CPSC 231 LEC 01 and SENG 300 LEC 01 apart    -> 13
    #   sections: CPSC 231 LEC 01 and LEC 02 together      -> 17
    everythingRows = dict(
        lectureSlots=["MO, 8:00, 2, 0, 0", "MO, 9:00, 1, 1, 0", "MO, 10:00, 1, 0, 0"],
        lectures=["CPSC 231 LEC 01, false", "CPSC 231 LEC 02, false", "SENG 300 LEC 01, false"],
        preferences=["MO, 9:00, CPSC 231 LEC 01, 5"],
        pairs=["CPSC 231 LEC 01, SENG 300 LEC 01"],
        partial=["CPSC 231 LEC 01, MO, 8:00", "CPSC 231 LEC 02, MO, 8:00",
                 "SENG 300 LEC 01, MO, 10:00"],
    )

    def testEverySoftRuleOnceWithWeightOne(self):
        self.assertEqual(self.score(**self.everythingRows), 7 + 5 + 13 + 17)

    def testEachWeightOnlyScalesItsOwnPart(self):
        # 2 x 7 + 3 x 5 + 4 x 13 + 5 x 17 = 14 + 15 + 52 + 85 = 166
        self.assertEqual(self.score(args=[2, 3, 4, 5, 7, 11, 13, 17], **self.everythingRows), 166)

    def testZeroWeightsTurnPartsOff(self):
        args = [0, 1, 0, 1, 7, 11, 13, 17]
        self.assertEqual(self.score(args=args, **self.everythingRows), 5 + 17)

    def testAllWeightsZero(self):
        self.assertEqual(self.score(args=[0, 0, 0, 0, 7, 11, 13, 17], **self.everythingRows), 0)

    def testZeroPenaltiesTurnPartsOff(self):
        # Preferences have no penalty argument, so only those are left: 5
        self.assertEqual(self.score(args=[1, 1, 1, 1, 0, 0, 0, 0], **self.everythingRows), 5)


if __name__ == "__main__":
    unittest.main()
