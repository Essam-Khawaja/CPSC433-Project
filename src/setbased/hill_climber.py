"""Hill-climbing search for lower-penalty timetables."""
from core.evaluator import Evaluator
from core.constraint_checker import ConstraintChecker
from model.problem_instance import ProblemInst

from core.assignment import Assignment
from .neighbourhood import NeighbourhoodGenerator
from .set_result import SetResult


class SetBasedHillClimb:
    def __init__(self, problem: ProblemInst, checker: ConstraintChecker, evaluator: Evaluator, budget)-> None:
        self.problem = problem  # The problem assignment
        self.checker = checker  # The constraint checker
        self.evaluator = evaluator  # The evaluator
        self.budget = budget    # The budget of the problem; how much we want to spend to solve it
        self.neighbourhood = NeighbourhoodGenerator(problem, checker)


    def search(self, initialAssignment: Assignment) -> SetResult:
        # Improvement starts from a complete valid timetable supplied by OR-tree search.
        # Every accepted move or swap must preserve that validity.
        if not self.checker.isValid(initialAssignment):
            raise ValueError("hill climbing requires a complete valid time table")

        
        currentAssignment = initialAssignment.copy()
        currentScore = self.evaluator.eval(currentAssignment, self.problem)


        while True:
            # No need to hill climb if already optimized
            if currentScore == 0:
                return SetResult("ZERO_PENALTY",currentAssignment, currentScore)

            bestAssignment = currentAssignment  # Stores the best assignment we have
            bestScore = currentScore    # Stores the best score we have

            # Compare all candidates against the same current timetable. Apply only
            # the best strict improvement after the scan, preserving input-order ties.
            for rule in self.neighbourhood.candidateRules(currentAssignment):
                # Check if no more budget
                if self.budget.expired():
                    # Keep any improvement found before the scan was interrupted.
                    return SetResult("TIMEOUT", bestAssignment, bestScore)

                # Every attempted rule counts, even if it violates a constraint.
                self.budget.consume()
                # Apply the rules from neighbourhood
                candidate = rule.apply(currentAssignment, self.problem, self.checker)
                if candidate is None:
                    continue

                # the last available step still pays for a full evaluation
                candidateScore = self.evaluator.eval(candidate, self.problem)

                # Equal or worse candidates cannot replace the best seen so far.
                if candidateScore < bestScore:
                    bestAssignment = candidate
                    bestScore = candidateScore

                # Check if optimized completely
                if bestScore == 0:
                    return SetResult("ZERO_PENALTY", bestAssignment, bestScore)

            
            if bestScore == currentScore:
                return SetResult("LOCAL_OPTIMUM", currentAssignment, currentScore)

            currentAssignment = bestAssignment
            currentScore = bestScore
