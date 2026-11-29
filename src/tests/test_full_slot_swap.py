import unittest

from core.assignment import Assignment
from core.constraint_checker import ConstraintChecker
from model.components import Lecture
from model.problem_instance import ProblemInst
from model.slot import Slot
from setbased.extension_rule import Move, Swap
from setbased.neighbourhood import NeighbourhoodGenerator

class FullSlotSwapTest(unittest.TestCase):
    def test_swap_succeeds_when_both_moves_fail(self):
        a = Lecture("CPSC 201 LEC 01", "CPSC", 201, False, "01")
        b = Lecture("CPSC 203 LEC 01", "CPSC", 203, False, "01")

        # After the time: total capacity, desired minimum, AL capacity.
        nine = Slot("LEC", "MO", "9:00", 1, 0, 0)
        ten = Slot("LEC", "MO", "10:00", 1, 0, 0)

        problem = ProblemInst(
            name="Full-slot swap test",
            lectures=[a, b],
            tutorials=[],
            lec_slots=[nine, ten],
            tut_slots=[],
            not_compatible=[],
            unwanted=[],
            preferences=[],
            pairs=[],
            partial_assignments=[],
        )
        checker = ConstraintChecker(problem)

        current = Assignment()
        current.add(a, nine)
        current.add(b, ten)
        self.assertTrue(checker.isValid(current))

        # Either move alone would overfill its destination.
        self.assertIsNone(Move(a, ten).apply(current, problem, checker))
        self.assertIsNone(Move(b, nine).apply(current, problem, checker))

        generator = NeighbourhoodGenerator(problem, checker)
        swaps = [
            rule for rule in generator.candidateRules(current)
            if isinstance(rule, Swap)
        ]
        self.assertEqual(len(swaps), 1)
        swapped = swaps[0].apply(current, problem, checker)

        if swapped is None:
            self.fail("A simultaneous swap between these full slots should work")

        self.assertTrue(checker.isValid(swapped))
        self.assertIs(swapped.placements[a], ten)
        self.assertIs(swapped.placements[b], nine)

        # Trying candidates must leave the starting timetable intact.
        self.assertIs(current.placements[a], nine)
        self.assertIs(current.placements[b], ten)