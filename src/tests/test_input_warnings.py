"""Lines about classes we never listed (or slots that aren't listed) get a warning and get skipped.

That's our interpretation: a rule about something we aren't scheduling can't change the
timetable, so we keep going instead of crashing. These check that:
- the warning shows up (so typos are still visible)
- the warning goes to stderr, never into the timetable
- everything else in the file still gets used
"""

import unittest

from helpers import buildInput, runProgram

# Two lectures that both fit in MO 8:00, and MO 9:00 as a second choice
baseRows = dict(
    lectureSlots=["MO, 8:00, 2, 0, 0", "MO, 9:00, 2, 0, 0"],
    lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
)


class InputWarningTest(unittest.TestCase):
    def assertWarnedAndSolved(self, run, warningPart):
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertIn("Warning", run.stderr)
        self.assertIn(warningPart, run.stderr)
        self.assertNotIn("Warning", run.stdout)
        self.assertTrue(run.stdout.startswith("Eval-value:"), msg=run.describe())

    def testNotCompatibleWithUnknownClass(self):
        run = runProgram(buildInput(notCompatible=["CPSC 231 LEC 01, CPSC 999 LEC 01"], **baseRows))
        self.assertWarnedAndSolved(run, "not compatible")

    def testNotCompatibleUnknownLineSkippedButGoodLineKept(self):
        # Only the bad line goes away, the good one still keeps the two lectures apart
        run = runProgram(buildInput(
            notCompatible=["CPSC 231 LEC 01, CPSC 999 LEC 01", "CPSC 231 LEC 01, SENG 300 LEC 01"],
            **baseRows))
        self.assertWarnedAndSolved(run, "CPSC 999 LEC 01")
        self.assertNotEqual(run.placements["CPSC 231 LEC 01"], run.placements["SENG 300 LEC 01"])

    def testUnwantedForUnknownClass(self):
        run = runProgram(buildInput(unwanted=["CPSC 999 LEC 01, MO, 8:00"], **baseRows))
        self.assertWarnedAndSolved(run, "unwanted")

    def testUnwantedForUnlistedSlot(self):
        # MO 10:00 isn't listed, so it has 0 rooms and nothing could go there anyway
        run = runProgram(buildInput(unwanted=["CPSC 231 LEC 01, MO, 10:00"], **baseRows))
        self.assertWarnedAndSolved(run, "Unknown slot")

    def testUnwantedForWrongKindOfSlot(self):
        # A lecture can't go in a tutorial-only slot, so the line means nothing
        run = runProgram(buildInput(unwanted=["CPSC 231 LEC 01, FR, 10:00"], **baseRows))
        self.assertWarnedAndSolved(run, "unwanted")

    def testUnwantedUnknownLineSkippedButGoodLineKept(self):
        run = runProgram(buildInput(
            unwanted=["CPSC 999 LEC 01, MO, 8:00", "CPSC 231 LEC 01, MO, 8:00"], **baseRows))
        self.assertWarnedAndSolved(run, "CPSC 999 LEC 01")
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "9:00"))

    def testPreferenceForUnknownClass(self):
        run = runProgram(buildInput(preferences=["MO, 8:00, CPSC 999 LEC 01, 5"], **baseRows))
        self.assertWarnedAndSolved(run, "preference")
        # The skipped preference must not add anything to the score
        self.assertEqual(run.score, 0)

    def testPreferenceForUnlistedSlot(self):
        # The D2L instructions say this one can just be ignored
        run = runProgram(buildInput(preferences=["MO, 15:00, CPSC 231 LEC 01, 5"], **baseRows))
        self.assertWarnedAndSolved(run, "preference")
        self.assertEqual(run.score, 0)

    def testPreferenceUsingD2lSampleTypos(self):
        # The D2L sample has preferences for labs that were never listed (LEC 01 LAB 02)
        run = runProgram(buildInput(
            preferences=["TU, 9:30, CPSC 231 LEC 01 LAB 02, 5", "MO, 9:00, CPSC 231 LEC 01, 7"],
            **baseRows))
        self.assertWarnedAndSolved(run, "LAB 02")
        # The good preference still counts: CPSC 231 should get MO 9:00
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "9:00"))
        self.assertEqual(run.score, 0)

    def testPairWithUnknownClass(self):
        run = runProgram(buildInput(pairs=["CPSC 231 LEC 01, CPSC 999 LEC 01"], **baseRows))
        self.assertWarnedAndSolved(run, "pair")
        self.assertEqual(run.score, 0)

    def testPartialAssignmentForUnknownClass(self):
        run = runProgram(buildInput(partial=["CPSC 999 LEC 01, MO, 8:00"], **baseRows))
        self.assertWarnedAndSolved(run, "partial assignment")
        self.assertNotIn("CPSC 999 LEC 01", run.placements)

    def testTutorialWhoseLectureIsMissing(self):
        # Still gets scheduled, just with a heads up
        run = runProgram(buildInput(
            tutorialSlots=["FR, 10:00, 1, 0, 0"],
            tutorials=["CPSC 999 LEC 01 TUT 01, false"],
            **baseRows))
        self.assertWarnedAndSolved(run, "no lecture found")
        self.assertIn("CPSC 999 LEC 01 TUT 01", run.placements)

    def testEveryKindOfWarningAtOnce(self):
        run = runProgram(buildInput(
            notCompatible=["CPSC 231 LEC 01, CPSC 999 LEC 01"],
            unwanted=["CPSC 999 LEC 01, MO, 8:00", "CPSC 231 LEC 01, MO, 10:00"],
            preferences=["MO, 8:00, CPSC 999 LEC 01, 5"],
            pairs=["CPSC 999 LEC 01, SENG 300 LEC 01"],
            partial=["CPSC 999 LEC 01, MO, 8:00"],
            **baseRows))
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.stderr.count("Warning"), 6, msg=run.describe())
        self.assertEqual(len(run.rows), 2)


if __name__ == "__main__":
    unittest.main()
