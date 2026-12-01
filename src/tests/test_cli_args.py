"""Command line arguments: python3 src/main.py inputFile + 8 numbers (extras allowed after)."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from helpers import buildInput, mainScript, projectRoot, runFile, runProgram

samplePath = "src/inputs/input.txt"

simpleInput = buildInput(
    lectureSlots=["MO, 8:00, 1, 0, 0"],
    lectures=["CPSC 231 LEC 01, false"],
)


def runWithArgs(arguments):
    # Runs main.py with exactly these arguments (no input file added for us)
    command = [sys.executable, "-B", str(mainScript)]

    for value in arguments:
        command.append(value)

    return subprocess.run(command, cwd=projectRoot, capture_output=True, text=True, timeout=60)


class CliArgumentTest(unittest.TestCase):
    def assertArgumentError(self, completed):
        self.assertEqual(completed.returncode, 2, msg=completed.stderr)
        self.assertIn("Argument error", completed.stderr)
        self.assertIn("Usage:", completed.stderr)
        self.assertEqual(completed.stdout, "")
        self.assertNotIn("Traceback", completed.stderr)

    def testNoArgumentsAtAll(self):
        self.assertArgumentError(runWithArgs([]))

    def testOnlyTheInputFile(self):
        self.assertArgumentError(runWithArgs([samplePath]))

    def testSevenNumbersIsOneTooFew(self):
        numbers = ["1", "1", "1", "1", "10", "10", "10"]
        self.assertArgumentError(runWithArgs([samplePath] + numbers))

    def testExtraArgumentsAfterTheEightNumbersAreIgnored(self):
        # The instructions say extra parameters can follow the required ones
        numbers = ["1", "1", "1", "1", "10", "10", "10", "10", "99", "abc"]
        run = runProgram(simpleInput, args=numbers)
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, 0)

    def testWordInsteadOfNumber(self):
        numbers = ["one", "1", "1", "1", "10", "10", "10", "10"]
        self.assertArgumentError(runWithArgs([samplePath] + numbers))

    def testDecimalNumber(self):
        numbers = ["1.5", "1", "1", "1", "10", "10", "10", "10"]
        self.assertArgumentError(runWithArgs([samplePath] + numbers))

    def testNegativeWeight(self):
        numbers = ["-1", "1", "1", "1", "10", "10", "10", "10"]
        self.assertArgumentError(runWithArgs([samplePath] + numbers))

    def testNegativePenalty(self):
        numbers = ["1", "1", "1", "1", "10", "10", "10", "-10"]
        self.assertArgumentError(runWithArgs([samplePath] + numbers))

    def testAllZerosGivesZeroScore(self):
        # The instructions say some examples use 0 weights
        run = runFile(projectRoot / "src" / "inputs" / "input.txt", args=["0"] * 8)
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, 0)

    def testHugeNumbersStillWork(self):
        run = runProgram(simpleInput, args=["1000000"] * 8)
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, 0)

    def testNumbersWithLeadingZerosAndPlusSign(self):
        run = runProgram(simpleInput, args=["01", "+1", "1", "1", "010", "10", "10", "10"])
        self.assertEqual(run.returncode, 0, msg=run.describe())

    def testMissingInputFile(self):
        run = runFile(projectRoot / "this_file_does_not_exist.txt")
        self.assertEqual(run.returncode, 2)
        self.assertIn("Input error", run.stderr)
        self.assertEqual(run.stdout, "")
        self.assertNotIn("Traceback", run.stderr)

    def testFolderInsteadOfFile(self):
        with TemporaryDirectory() as folder:
            run = runFile(Path(folder))

        self.assertEqual(run.returncode, 2)
        self.assertIn("Input error", run.stderr)
        self.assertNotIn("Traceback", run.stderr)

    def testCompletelyEmptyFile(self):
        # Our interpretation: nothing to schedule, so an empty timetable with score 0
        run = runProgram("")
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, 0)
        self.assertEqual(run.rows, [])

    def testFileWithOnlyHeaders(self):
        run = runProgram(buildInput())
        self.assertEqual(run.returncode, 0, msg=run.describe())
        self.assertEqual(run.score, 0)


if __name__ == "__main__":
    unittest.main()
