"""Does the search actually find the best timetable?

The big one here runs the real program on lots of random small problems and compares it with
the brute force reference solver (reference_solver.py), which has tried every single timetable
and so knows the true best score. For each problem the program has to:
- say "no timetable" exactly when there really isn't one
- print a timetable that follows every hard rule
- print the score that timetable really has
- and that score has to be the best one possible
"""

import random
import unittest

from helpers import buildInput, fixturesFolder, largeInput, runFile, runProgram
from reference_solver import RefProblem, randomArgs, randomInstance, toInputText

randomProblemCount = 150


class SearchTest(unittest.TestCase):
    def testMatchesBruteForceOnRandomProblems(self):
        rng = random.Random(2026)

        for index in range(randomProblemCount):
            instance = randomInstance(rng)
            args = randomArgs(rng)
            inputText = toInputText(instance, name=f"Random{index}")

            with self.subTest(problem=index):
                reference = RefProblem(instance)
                bestScore, validCount = reference.bestScore(args)
                run = runProgram(inputText, args=args)
                details = f"\nargs: {args}\ninput:\n{inputText}\n{run.describe()}"

                if bestScore is None:
                    self.assertEqual(run.returncode, 1, msg="should be impossible" + details)
                    continue

                self.assertEqual(run.returncode, 0, msg="should have a timetable" + details)

                placements = reference.placementsFromRun(run)
                self.assertIsNotNone(placements, msg="printed something unknown" + details)
                self.assertEqual(reference.violations(placements), [], msg=details)
                self.assertEqual(run.score, reference.score(placements, args),
                                 msg="printed score is wrong for this timetable" + details)
                self.assertEqual(run.score, bestScore,
                                 msg=f"best possible is {bestScore}" + details)

    def testSameAnswerEveryTime(self):
        # Fixed random seed, so running it twice has to print exactly the same thing
        for name in ("43_original", "39_weights_0", "16_incompatible_TT"):
            with self.subTest(name=name):
                first = runFile(fixturesFolder / f"{name}.txt")
                second = runFile(fixturesFolder / f"{name}.txt")
                self.assertEqual(first.stdout, second.stdout)

    def testGetsPastTheLocalOptimumInTheD2lSample(self):
        # One move or swap at a time gets stuck at 33 here, the best is 30
        run = runFile(fixturesFolder / "43_original.txt")
        self.assertEqual(run.score, 30, msg=run.describe())

    def testNeedsBacktracking(self):
        # Trying slots in order puts A at MO 8:00 first, which leaves B nowhere to go.
        # The search has to back up and try A at MO 9:00
        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 1, 0, 0", "MO, 9:00, 1, 0, 0"],
            lectures=["CPSC 231 LEC 01, false", "SENG 300 LEC 01, false"],
            unwanted=["SENG 300 LEC 01, MO, 9:00"]))
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.placements["SENG 300 LEC 01"], ("MO", "8:00"))
        self.assertEqual(run.placements["CPSC 231 LEC 01"], ("MO", "9:00"))

    def testLongChainOfForcedChoices(self):
        # 8 lectures, 8 one-room slots, each lecture can only use "its" slot or the next one,
        # and the last can only use the last slot. Only one valid timetable exists
        slots = []
        lectures = []
        unwanted = []

        for index in range(8):
            slots.append(f"MO, {8 + index}:00, 1, 0, 0")
            lectures.append(f"CPSC {200 + index} LEC 01, false")

        for index in range(8):
            for slotIndex in range(8):
                if slotIndex == index:
                    continue

                if slotIndex == index + 1:
                    continue

                unwanted.append(f"CPSC {200 + index} LEC 01, MO, {8 + slotIndex}:00")

        # The last lecture only has its own slot, which forces the one before it, and so on
        run = runProgram(buildInput(lectureSlots=slots, lectures=lectures, unwanted=unwanted))
        self.assertEqual(run.returncode, 0, msg=run.describe())

        for index in range(8):
            expected = ("MO", f"{8 + index}:00")
            self.assertEqual(run.placements[f"CPSC {200 + index} LEC 01"], expected)

    def testSmallImpossibleInputIsFoundQuickly(self):
        # 4 lectures that all clash with each other, only 3 slots
        lectures = []
        notCompatible = []

        for first in range(4):
            lectures.append(f"CPSC {200 + first} LEC 01, false")

            for second in range(first + 1, 4):
                notCompatible.append(f"CPSC {200 + first} LEC 01, CPSC {200 + second} LEC 01")

        run = runProgram(buildInput(
            lectureSlots=["MO, 8:00, 4, 0, 0", "MO, 9:00, 4, 0, 0", "MO, 10:00, 4, 0, 0"],
            lectures=lectures, notCompatible=notCompatible))
        self.assertEqual(run.returncode, 1, msg=run.describe())
        self.assertLess(run.elapsed, 10)

    def testStopsRightAwayAtZero(self):
        # All weights 0 means every timetable scores 0, so there's nothing to improve
        run = runProgram(largeInput(60), args=["0"] * 8)
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, 0)
        self.assertLess(run.elapsed, 20, msg="should stop as soon as it hits 0")


if __name__ == "__main__":
    unittest.main()
