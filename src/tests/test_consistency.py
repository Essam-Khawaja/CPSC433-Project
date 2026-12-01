"""Checks that the program's own pieces agree with each other.

- checkChange (the fast check for one new class) always gives the same answer as
  checkConstraints (the full check), on lots of random partial timetables
- trying a move or swap never changes the timetable it started from
- the room counts an Assignment keeps are always right
"""

import json
import random
import sys
import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from core.assignment import Assignment
from core.constraint_checker import ConstraintChecker
from core.step_budget import StepBudget
from main import readProblem
from ortree.or_tree_search import ORTreeSearch
from setbased.neighbourhood import NeighbourhoodGenerator

from helpers import fixturesFolder
from reference_solver import randomInstance, toInputText


def loadQuietly(path):
    # readProblem can print warnings, we don't want those all over the test output
    realStderr = sys.stderr
    sys.stderr = StringIO()

    try:
        return readProblem(str(path))
    finally:
        sys.stderr = realStderr


def problemsToCheck():
    """Every fixture that loads, plus a bunch of random small problems."""
    problems = []
    manifest = json.loads((fixturesFolder / "manifest.json").read_text())

    for case in manifest:
        if case["status"] == "error":
            continue

        problems.append((case["case"], loadQuietly(fixturesFolder / f"{case['case']}.txt")))

    rng = random.Random(7)

    with TemporaryDirectory() as folder:
        for index in range(60):
            path = Path(folder) / f"random{index}.txt"
            path.write_text(toInputText(randomInstance(rng)))
            problems.append((f"random{index}", loadQuietly(path)))

    return problems


def slotsFor(problem, component):
    if component.is_lecture():
        return problem.lec_slots

    return problem.tut_slots


def randomPartialTimetable(problem, checker, rng):
    # Place classes one at a time in random legal slots, skipping some on purpose
    assignment = Assignment()
    order = list(problem.components)
    rng.shuffle(order)

    for component in order:
        if rng.random() < 0.4:
            continue

        slots = list(slotsFor(problem, component))
        rng.shuffle(slots)

        for slot in slots:
            if checker.checkChange(component, slot, assignment):
                assignment.add(component, slot)
                break

    return assignment


def countsFromPlacements(assignment):
    counts = {}
    alCounts = {}

    for component, slot in assignment.placements.items():
        counts[slot] = counts.get(slot, 0) + 1

        if component.al_required:
            alCounts[slot] = alCounts.get(slot, 0) + 1

    return counts, alCounts


def withoutZeros(counts):
    # remove() leaves 0 entries behind, which is fine, so ignore them when comparing
    cleaned = {}

    for slot, count in counts.items():
        if count == 0:
            continue

        cleaned[slot] = count

    return cleaned


class ConsistencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problems = problemsToCheck()

    def testFastCheckAgreesWithFullCheck(self):
        rng = random.Random(0)

        for name, problem in self.problems:
            checker = ConstraintChecker(problem)

            # Big fixtures are slow to compare slot by slot, so fewer rounds for them
            rounds = 40

            if len(problem.components) > 50:
                rounds = 1

            for roundNumber in range(rounds):
                assignment = randomPartialTimetable(problem, checker, rng)

                # Everything built with checkChange has to pass the full check too
                self.assertTrue(checker.checkConstraints(assignment), msg=name)

                for component in problem.components:
                    if component in assignment.placements:
                        continue

                    for slot in slotsFor(problem, component):
                        trial = assignment.copy()
                        trial.placements[component] = slot
                        fast = checker.checkChange(component, slot, assignment)
                        full = checker.checkConstraints(trial)

                        if fast != full:
                            self.fail(f"{name}: {component} at {slot} fast={fast} full={full}")

    def testMovesAndSwapsNeverChangeTheStartingTimetable(self):
        for name, problem in self.problems:
            if len(problem.components) > 50:
                continue

            checker = ConstraintChecker(problem)

            # Moves and swaps only ever get complete valid timetables, so grab one from the OR-tree
            result = ORTreeSearch(problem, checker, StepBudget(10000)).search()

            if result.outcome != "SUCCESS":
                continue

            assignment = result.assignment

            placementsBefore = dict(assignment.placements)
            countsBefore = dict(assignment.counts)
            alCountsBefore = dict(assignment.al_counts)

            for rule in NeighbourhoodGenerator(problem, checker).candidateRules(assignment):
                candidate = rule.apply(assignment, problem, checker)

                if candidate is not None:
                    with self.subTest(name=name):
                        # A candidate that comes back has to be a valid full timetable
                        self.assertTrue(checker.isValid(candidate))
                        counts, alCounts = countsFromPlacements(candidate)
                        self.assertEqual(withoutZeros(candidate.counts), counts)
                        self.assertEqual(withoutZeros(candidate.al_counts), alCounts)

            self.assertEqual(assignment.placements, placementsBefore, msg=name)
            self.assertEqual(assignment.counts, countsBefore, msg=name)
            self.assertEqual(assignment.al_counts, alCountsBefore, msg=name)

    def testCountsStayRightThroughAddRemoveAndCopy(self):
        rng = random.Random(2)

        for name, problem in self.problems:
            checker = ConstraintChecker(problem)
            assignment = randomPartialTimetable(problem, checker, rng)
            copy = assignment.copy()

            # Take half the classes back out of the copy
            placed = list(copy.placements)

            for component in placed[: len(placed) // 2]:
                copy.remove(component)

            counts, alCounts = countsFromPlacements(copy)
            self.assertEqual(withoutZeros(copy.counts), counts, msg=name)
            self.assertEqual(withoutZeros(copy.al_counts), alCounts, msg=name)

            # And the original didn't notice any of that
            counts, alCounts = countsFromPlacements(assignment)
            self.assertEqual(withoutZeros(assignment.counts), counts, msg=name)
            self.assertEqual(withoutZeros(assignment.al_counts), alCounts, msg=name)


if __name__ == "__main__":
    unittest.main()
