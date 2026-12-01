"""Input files that look a bit different but are still valid, so they all have to work."""

import unittest

from helpers import buildInput, runProgram

# One lecture + its tutorial, with exactly one place each can go
# Best answer is always: lecture MO 8:00, tutorial FR 10:00, score 0
baseRows = dict(
    lectureSlots=["MO, 8:00, 1, 0, 0"],
    tutorialSlots=["FR, 10:00, 1, 0, 0"],
    lectures=["CPSC 231 LEC 01, false"],
    tutorials=["CPSC 231 LEC 01 TUT 01, false"],
)


class InputFormatTest(unittest.TestCase):
    def assertSolved(self, run, expectedScore=0):
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, expectedScore, msg=run.describe())
        self.assertNotIn("Traceback", run.stderr)

    def testPlainInput(self):
        run = runProgram(buildInput(**baseRows))
        self.assertSolved(run)
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "8:00"))
        self.assertEqual(run.placements["CPSC 231 LEC 01 TUT 01"], ("FR", "10:00"))

    def testExtraSpacesAroundCommas(self):
        text = buildInput(
            lectureSlots=["MO ,   8:00 ,1,   0 ,0"],
            tutorialSlots=["  FR,10:00 , 1,0,  0  "],
            lectures=["CPSC 231 LEC 01 ,   false"],
            tutorials=["CPSC 231 LEC 01 TUT 01,false"],
        )
        self.assertSolved(runProgram(text))

    def testNoSpacesAtAll(self):
        text = buildInput(
            lectureSlots=["MO,8:00,1,0,0"],
            tutorialSlots=["FR,10:00,1,0,0"],
            lectures=["CPSC 231 LEC 01,false"],
            tutorials=["CPSC 231 LEC 01 TUT 01,false"],
        )
        self.assertSolved(runProgram(text))

    def testExtraSpacesInsideIdentifiers(self):
        # The D2L sample itself has "CPSC 231 LEC  01" with two spaces
        text = buildInput(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=["FR, 10:00, 1, 0, 0"],
            lectures=["CPSC  231   LEC 01, false"],
            tutorials=["CPSC 231 LEC   01 TUT 01, false"],
            partial=["CPSC 231  LEC 01, MO, 8:00"],
        )
        run = runProgram(text)
        self.assertSolved(run)
        self.assertIn("CPSC 231 LEC 01", run.placements)

    def testTabsAroundFields(self):
        text = buildInput(
            lectureSlots=["MO,\t8:00,\t1,\t0,\t0"],
            tutorialSlots=["FR,\t10:00,\t1,\t0,\t0"],
            lectures=["CPSC 231 LEC 01,\tfalse"],
            tutorials=["CPSC 231 LEC 01 TUT 01,\tfalse"],
        )
        self.assertSolved(runProgram(text))

    def testWindowsLineEndings(self):
        text = buildInput(**baseRows)
        self.assertSolved(runProgram(text, newline="\r\n"))

    def testWindowsByteOrderMark(self):
        # Notepad likes to put an invisible marker at the start of the file
        self.assertSolved(runProgram(buildInput(**baseRows), encoding="utf-8-sig"))

    def testManyBlankLinesBetweenSections(self):
        text = buildInput(**baseRows).replace("\n\n", "\n\n\n\n\n")
        self.assertSolved(runProgram(text))

    def testNoBlankLinesBetweenSections(self):
        text = buildInput(**baseRows).replace("\n\n", "\n")
        self.assertSolved(runProgram(text))

    def testNoNewlineAtEndOfFile(self):
        self.assertSolved(runProgram(buildInput(**baseRows).rstrip("\n")))

    def testHeadersInDifferentCase(self):
        text = buildInput(**baseRows).replace("Lecture slots:", "LECTURE SLOTS:")
        text = text.replace("Tutorials:", "tutorials:")
        self.assertSolved(runProgram(text))

    def testHeaderWithSpaceBeforeColon(self):
        text = buildInput(**baseRows).replace("Lectures:", "Lectures :")
        self.assertSolved(runProgram(text))

    def testLowercaseDays(self):
        text = buildInput(
            lectureSlots=["mo, 8:00, 1, 0, 0"],
            tutorialSlots=["Fr, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            tutorials=["CPSC 231 LEC 01 TUT 01, false"],
            partial=["CPSC 231 LEC 01, mo, 8:00"],
        )
        self.assertSolved(runProgram(text))

    def testLeadingZeroTimes(self):
        # 08:00 in one place and 8:00 in another is the same time
        text = buildInput(
            lectureSlots=["MO, 08:00, 1, 0, 0"],
            tutorialSlots=["FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            tutorials=["CPSC 231 LEC 01 TUT 01, false"],
            partial=["CPSC 231 LEC 01, MO, 8:00"],
        )
        self.assertSolved(runProgram(text))

    def testBooleansInAnyCase(self):
        text = buildInput(
            lectureSlots=["MO, 8:00, 1, 0, 1"],
            tutorialSlots=["FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, TRUE"],
            tutorials=["CPSC 231 LEC 01 TUT 01, False"],
        )
        self.assertSolved(runProgram(text))

    def testLabsAreTreatedLikeTutorials(self):
        text = buildInput(
            lectureSlots=["MO, 8:00, 1, 0, 0"],
            tutorialSlots=["MO, 8:00, 1, 0, 0", "FR, 10:00, 1, 0, 0"],
            lectures=["DATA 201 LEC 01, false"],
            tutorials=["DATA 201 LEC 01 LAB 01, false"],
        )
        run = runProgram(text)
        self.assertSolved(run)
        # The lab can't be at MO 8:00 with its own lecture
        self.assertEqual(run.placements["DATA 201 LEC 01 LAB 01"], ("FR", "10:00"))

    def testNameWithCommasAndColons(self):
        text = buildInput(name="Fall 2026, Test: number 1", **baseRows)
        self.assertSolved(runProgram(text))

    def testNameThatEndsWithAColon(self):
        # Clear input: a name is just text. A trailing colon shouldn't make it a header
        text = buildInput(name="Example:", **baseRows)
        self.assertSolved(runProgram(text))

    def testEmptyNameSection(self):
        text = buildInput(name="", **baseRows)
        self.assertSolved(runProgram(text))

    def testSectionsWithNoRows(self):
        # Every header present, most sections empty
        text = buildInput(lectureSlots=["MO, 8:00, 1, 0, 0"], lectures=["CPSC 231 LEC 01, false"])
        self.assertSolved(runProgram(text))

    def testTutorialsOnlyNoLectures(self):
        text = buildInput(
            tutorialSlots=["FR, 10:00, 1, 0, 0"],
            tutorials=["CPSC 231 TUT 01, false"],
        )
        self.assertSolved(runProgram(text))

    def testSlotsListedInAnyOrder(self):
        text = buildInput(
            lectureSlots=["TU, 18:30, 1, 0, 0", "MO, 20:00, 1, 0, 0", "MO, 8:00, 1, 0, 0"],
            tutorialSlots=["FR, 18:00, 1, 0, 0", "FR, 10:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false"],
            tutorials=["CPSC 231 LEC 01 TUT 01, false"],
        )
        self.assertSolved(runProgram(text))

    def testEveryValidSlotCanBeListed(self):
        # 21 lecture slots and 32 tutorial slots in total, all allowed
        lectureSlots = []

        for start in range(480, 1260, 60):
            lectureSlots.append(f"MO, {start // 60}:00, 1, 0, 0")

        for start in range(480, 1200, 90):
            lectureSlots.append(f"TU, {start // 60}:{start % 60:02d}, 1, 0, 0")

        tutorialSlots = []

        for start in range(480, 1260, 60):
            tutorialSlots.append(f"MO, {start // 60}:00, 1, 0, 0")
            tutorialSlots.append(f"TU, {start // 60}:00, 1, 0, 0")

        for start in range(480, 1200, 120):
            tutorialSlots.append(f"FR, {start // 60}:00, 1, 0, 0")

        text = buildInput(lectureSlots=lectureSlots, tutorialSlots=tutorialSlots)
        self.assertSolved(runProgram(text))


if __name__ == "__main__":
    unittest.main()
