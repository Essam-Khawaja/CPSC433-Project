"""Soft-constraint scoring: eval and deltaMove."""

import sys

class Evaluator:
    def __init__(self, problem, w_minfilled, w_pref, w_pair, w_secdiff, pen_lecturemin, pen_tutorialmin, pen_notpaired, pen_section):
        # REQUIRE weights, penalties, and preference values are nonnegative integers.
        # Zero weights are valid and disable that category's penalty.
        # Weights and penalties come from CLI configuration, not readInput().
        inputs = {"w_minfilled": w_minfilled, "w_pref": w_pref, "w_pair": w_pair, "w_secdiff": w_secdiff, "pen_lecturemin": pen_lecturemin, "pen_tutorialmin": pen_tutorialmin, "pen_notpaired": pen_notpaired, "pen_section": pen_section}
        for type_name, value in inputs.items():
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"{type_name} must be a nonnegative integer, got {value}")
        # Check for nonnegative integers in the preference values
        for (component, slot, value) in problem.preferences:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"preference for {component} at {slot} must be nonnegative, got {value}")

        # Store problem, weights, and penalties
        self.problem = problem
        self.w_minfilled = w_minfilled
        self.w_pref = w_pref
        self.w_pair = w_pair
        self.w_secdiff = w_secdiff
        self.pen_lecturemin = pen_lecturemin
        self.pen_tutorialmin = pen_tutorialmin
        self.pen_notpaired = pen_notpaired
        self.pen_section = pen_section

        # Sort the lecture sections into piles by course once (see buildSectionGroups)
        self.sectionGroups = self.buildSectionGroups()

    def buildSectionGroups(self):
        # Sort the lectures into piles by course, e.g. all the CPSC 231 sections together
        # Only sections of the same course can ever get the section penalty, so evalSecdiff
        # only has to look inside each pile. The lectures never change during the search,
        # so doing this once here is enough
        groups = {}

        for lecture in self.problem.lectures:
            course = (lecture.program, lecture.number)

            if course not in groups:
                groups[course] = []

            groups[course].append(lecture)

        return list(groups.values())

    def eval(self, assignment, problem):
        placed = len(assignment.placements)
        total = len(problem.components)
        if placed != total:
            raise ValueError(f"assignment is incomplete: {placed} of {total} components placed")
        return (self.w_minfilled * self.evalMinfilled(assignment) + self.w_pref * self.evalPref(assignment) + self.w_pair * self.evalPair(assignment) + self.w_secdiff * self.evalSecdiff(assignment))

    def evalMinfilled(self, assignment):
        score = 0
        # Charge per missing component, including slots with zero assignments.
        for slot in self.problem.lec_slots:
            missing = max(0, slot.min_desired - assignment.counts.get(slot,0))
            score = score + self.pen_lecturemin * missing

        for slot in self.problem.tut_slots:
            missing = max(0, slot.min_desired - assignment.counts.get(slot, 0))
            score = score + self.pen_tutorialmin * missing

        return score

    def evalPref(self, assignment):
        score = 0
        for (component, preferred_slot, value) in self.problem.preferences:
            if assignment.placements[component] is not preferred_slot:
                score = score + value

        return score

    def evalPair(self, assignment):
        # Heads up, this is a small change from our proposal (Sec 2.3)!
        # The proposal only paired lectures with lectures or tutorials with tutorials,
        # but the D2L input format also lets a lecture be paired with a tutorial
        # Those never share a slot object, so "paired" here means same day and same start time
        # Just overlapping isn't enough, and each request only gets counted once
        score = 0

        for (a, b) in self.problem.pairs:
            firstSlot = assignment.placements[a]
            secondSlot = assignment.placements[b]

            if firstSlot.day != secondSlot.day:
                score = score + self.pen_notpaired
                continue

            if firstSlot.start != secondSlot.start:
                score = score + self.pen_notpaired

        return score

    def evalSecdiff(self, assignment):
        score = 0
        # Count unordered pairs of lecture sections of the same course once.
        # Only compares inside each course's pile, way faster than checking every pair of lectures
        for sections in self.sectionGroups:
            for i in range(len(sections)):
                for j in range(i + 1, len(sections)):
                    firstSection = sections[i]
                    secondSection = sections[j]

                    if assignment.placements[firstSection] is assignment.placements[secondSection]:
                        score = score + self.pen_section

        return score

    def deltaMove(self, assignment, move, checker):
        # TODO: Align both eval calls below with the signature used by the hill
        # climber. Test a legal move against its two full scores and an illegal
        # move against None.
        # Correct baseline first; optimize affected terms only if needed later.
        candidate = move.apply(assignment, self.problem, checker)
        if candidate is None:
            return None

        # A negative delta is an improvement. The hill climber initially uses full eval for moves and swaps, so it does not depend on an optimized deltaMove.
        try:
            return self.eval(candidate) - self.eval(assignment)
        except TypeError as error:
            # Keep the traceback so we can inspect this helper during the demo.
            print(f"deltaMove failed; check the eval arguments: {error}", file=sys.stderr)
            raise
