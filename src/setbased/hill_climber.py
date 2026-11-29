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
        # TODO: Pass the shared checker when updating NeighbourhoodGenerator's constructor.
        self.neighbourhood = NeighbourhoodGenerator(problem)


    def search(self, initialAssignment: Assignment) -> SetResult:
        # TODO: Finish the rename consistently; current/best are still used below. -> Done Completely
        # 1. Initialize currentAssignment from the valid starting timetable.
        # 2. Start each scan with bestAssignment equal to currentAssignment.
        # 3. Generate candidates from currentAssignment; retain the lowest-score one.
        # 4. Update currentAssignment from bestAssignment after the scan.
        # 5. Return that same currentAssignment on every stopping path.
        # Preserve strict improvement and retain any improvement found before timeout.
        # Make sure it still is within hard constraints
        if not self.checker.isValid(initialAssignment):
            raise ValueError("hill climbing requires a complete valid time table")

        
        currentAssignment = initialAssignment.copy()
        currentScore = self.evaluator.eval(currentAssignment, self.problem)

        # print("Starting hill-climber score:", currentScore) Kept for debugging puposes

        while True:
            # No need to hill climb if already optimized
            if currentScore == 0:
                return SetResult("ZERO_PENALTY",currentAssignment, currentScore)

            bestAssignment = currentAssignment  # Stores the best assignment we have
            bestScore = currentScore    # Stores the best score we have
            # scanComplete = True # For knowing if the loop scan is done

            # Through all the candidates by the neighbourhood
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

                # Update best score if its less than the current one
                # The best score in this case would be the minimum; that is why we use less than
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
