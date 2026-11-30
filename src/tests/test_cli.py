import subprocess           # Lets the test run scheduler as a separate program.
import sys                  # Tells it which Python interpreter to use.
import unittest             # Provides the test runner and lets you use assertEqual. Finds methods that start with test_ and runs them.
from pathlib import Path    # Helps it find files and folders.

# Group our timetable tests together.
class TimetableCliTest(unittest.TestCase):
    def test_sample_timetable(self):
        # Path to the file being executed here, `test_cli.py`.
        # .resolve() gets the full path from my file explorer.
        # Go two parent folders up (like doing cd .. twice).
        project_root = Path(__file__).resolve().parents[2]
        result = subprocess.run(
            [
                sys.executable, "src/main.py", "src/inputs/input.txt",
                "1", "0", "1", "0", "10", "10", "10", "10",
            ],
            cwd=project_root,       # Starts the command two parents up.
            capture_output=True,    # Save what the program prints so that the test can examine it.
            text=True,              # Gives that output as Python strings.
        )

        # "result" saves the information about the finished run. Assert that the return code is 0, our scheduler's success code.
        # If crash, show the error output from "result.stderr".
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        # Split the output at each newline. lines[0] = "Eval-value: 20", lines[1] = "CPSC 231 LEC 01 : MO, 9:00", etc.
        lines = result.stdout.splitlines()
        # Given the above input, assert that our outcome is equal to an eval-value of 20.
        self.assertEqual(lines[:1], ["Eval-value: 20"])

        # Check that each of the eight expected classes appears exactly once.
        # We want to avoid a scenario where only the eval-value is printed and nothing else, for example.
        
        # Collect the input lectures and tutorials.
        # Set the path, create an empty list, and initialize section as none.
        input_path = project_root / "src" / "inputs" / "input.txt"
        expected_classes = []
        section = None

        # For each line in input, strip it, and then set section if we can and collect expected classes.
        for line in input_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()

            if line.endswith(":"):
                section = line[:-1] # Section will be either "Lecture" or "Tutorial".
            elif line and section in ("Lectures", "Tutorials"):
                # Class name is the first part of the line before the comma.
                class_name = line.split(",", 1)[0].strip()
                # Append it to our list of expected classes.
                expected_classes.append(class_name)

        # Collect the output lectures and tutorials.
        placement_rows = lines[1:]  # Cut out eval-value from output.
        outputted_classes = []

        # Collect the outputted classes.
        for row in placement_rows:
            outputted_classes.append(row.split(" : ", 1)[0])

        # Check that each name occurs exactly once in each list.
        self.assertCountEqual(outputted_classes, expected_classes)