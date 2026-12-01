"""Runs every input in tests/fixtures and checks it against fixtures/manifest.json.

Each manifest entry says what should happen: "optimal" (has to print exactly this best score),
"unsatisfiable" (has to say no timetable exists) or "error" (has to stop with an input error).
Only the score gets compared, not the exact timetable, since ties are allowed.

Notes from whoever made these:
- the CPSC 851/913 bookings have no active learning requirement
- pairs count as paired when they have the same day and start time
- preferences for slots that aren't listed get ignored
- the 44_scale ones are big fixed timetables, they check correctness, not search speed
"""

import json
import unittest

from helpers import fixturesFolder, noTimetableMessage, runFile


class FixtureTest(unittest.TestCase):
    def testEveryFixture(self):
        manifest = json.loads((fixturesFolder / "manifest.json").read_text())

        for case in manifest:
            with self.subTest(case=case["case"], description=case["description"]):
                run = runFile(fixturesFolder / f"{case['case']}.txt", args=case["args"])

                if case["status"] == "optimal":
                    self.assertEqual(run.returncode, 0, msg=run.describe())
                    self.assertEqual(run.score, case["optimal_eval"], msg=run.describe())

                if case["status"] == "unsatisfiable":
                    self.assertEqual(run.returncode, 1, msg=run.describe())
                    self.assertIn(noTimetableMessage, run.stderr)

                if case["status"] == "error":
                    self.assertEqual(run.returncode, 2, msg=run.describe())
                    self.assertIn("Input error", run.stderr)


if __name__ == "__main__":
    unittest.main()
