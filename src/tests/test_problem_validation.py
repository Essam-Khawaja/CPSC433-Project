import unittest
from pathlib import Path

from core.constraint_checker import ConstraintChecker
from main import readProblem
from tempfile import TemporaryDirectory

class ProblemValidationTest(unittest.TestCase):
    def setUp(self):
        # Load a fresh copy of input.txt before each test.
        sample = Path(__file__).resolve().parents[1] / "inputs" / "input.txt"
        self.problem = readProblem(sample)
        self.checker = ConstraintChecker(self.problem)

    def test_valid_sample_passes(self):
        # The original input should pass without an error.
        self.checker.validateProblem()

    def test_duplicate_lecture_slot_is_rejected(self):
        # Add the same slot again after reading the input.
        self.problem.lec_slots.append(self.problem.lec_slots[0])

        with self.assertRaisesRegex(ValueError, "Duplicate slot"):
            self.checker.validateProblem()

    def test_duplicate_component_id_is_rejected(self):
        # Add the first component again so its ID shows up twice.
        self.problem.components.append(self.problem.components[0])

        with self.assertRaisesRegex(ValueError, "Duplicate component ID"):
            self.checker.validateProblem()

    def test_invalid_slot_pattern_is_rejected(self):
        # End the lecture one minute later than it should.
        self.problem.lec_slots[0].end += 1

        with self.assertRaisesRegex(ValueError, "Invalid slot pattern"):
            self.checker.validateProblem()

    def test_negative_capacity_is_rejected(self):
        # Give the slot a negative capacity to see if the checker catches it.
        self.problem.lec_slots[0].max_capacity = -1

        with self.assertRaisesRegex(ValueError, "nonnegative integers"):
            self.checker.validateProblem()

    def test_al_capacity_above_total_is_rejected(self):
        # Set the number of AL rooms higher than the total number of rooms.
        slot = self.problem.lec_slots[0]
        slot.al_max_capacity = slot.max_capacity + 1

        with self.assertRaisesRegex(ValueError, "Active-learning capacity exceeds total"):
            self.checker.validateProblem()

    def test_lecture_fixed_to_tutorial_slot_is_rejected(self):
        # Try fixing a lecture to a slot meant for tutorials.
        lecture = self.problem.lectures[0]
        tutorial_slot = self.problem.tut_slots[0]
        self.problem.partial.append((lecture, tutorial_slot))

        with self.assertRaisesRegex(ValueError, "Invalid fixed slot"):
            self.checker.validateProblem()

    def test_self_incompatibility_is_rejected(self):
        # Put the same lecture on both sides of the conflict.
        lecture = self.problem.lectures[0]
        self.problem.not_compatible.append((lecture, lecture))

        with self.assertRaisesRegex(ValueError, "incompatible with itself"):
            self.checker.validateProblem()

    def test_missing_required_assessment_is_rejected(self):
        sample = Path(__file__).resolve().parents[1] / "inputs" / "input.txt"

        # Change 231 to 351 everywhere so the input still has matching references.
        text = sample.read_text(encoding="utf-8").replace("CPSC 231", "CPSC 351")

        with TemporaryDirectory() as folder:
            path = Path(folder) / "assessment.txt"
            path.write_text(text, encoding="utf-8")
            problem = readProblem(path)

        # 351 should add one 851 assessment, even with two lecture sections.
        checker = ConstraintChecker(problem)
        self.assertEqual(
            [booking.id for booking in problem.special_bookings],
            ["CPSC 851 TUT 01"],
        )
        checker.validateProblem()

        # Remove the booking from the list and check that validation catches it.
        problem.special_bookings.clear()

        with self.assertRaisesRegex(ValueError, "Incorrect assessment bookings"):
            checker.validateProblem()