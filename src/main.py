#!/usr/bin/env python3
"""Run OR-tree search followed by set-based improvement."""

# Needed to read arguments through the command line interface.
from setbased.set_result import SetResult
from core.assignment import Assignment
from ortree.or_result import OrResult
import random
import sys

# All of our lovely classes.
from model.components import Component
from core.constraint_checker import ConstraintChecker
from core.evaluator import Evaluator
from core.time_budget import TimeBudget
from model.parser import readInput
from model.problem_instance import ProblemInst
from ortree.or_tree_search import ORTreeSearch
from setbased.hill_climber import SetBasedHillClimb
from output.output_writer import OutputWriter

# Helper class; returns the number if it is positive otherwise gives out an error.
def checkInteger(name, value) -> int:
    # Try casting the input value from the terminal to an integer.
    try:
        number = int(value)
    # If it fails, we catch the ValueError and raise a new one with a more descriptive message.
    except ValueError as error:
        raise ValueError(f"{name} must be an integer, got '{value}'") from error

    # Weights and 
    if number < 0:
        raise ValueError(f"{name} must be nonnegative")

    return number

# Check if the argument is in format.
def checkArgs(arguments) -> dict:
    # The instructions say extra arguments can come after the first 9, so only too few is a problem
    # zip below only reads the first 8 numbers, so any extras just get ignored
    if len(arguments) < 9:
        raise ValueError("Expected an input filename and at least eight numeric arguments")

    numericNames = (
        "wMinFilled",
        "wPref",
        "wPair",
        "wSecDiff",
        "penLectureMin",
        "penTutorialMin",
        "penNotPaired",
        "penSection",
    )

    # args will be the dictionary we use.
    # CLI inputs should be a 1D list; this makes it easier to access.
    args = {"inputPath": arguments[0]}

    # The zip function allows us to link the first item from each sequence together, then the second item from each sequence, and so on.
    # It allows us to create a 2D array fast and then iterate over it.
    # Essentially, this would create [(numericNames[0], arguments[0]), (numericNames[1], arguments[1]), ...], and we can iterate over that.
    for name, value in zip(numericNames, arguments[1:]):
        args[name] = checkInteger(name, value)

    return args

def readProblem(inputPath) -> ProblemInst:
    data = readInput(inputPath)

    return ProblemInst(
        name=data["name"],
        lectures=data["lectures"],
        tutorials=data["tutorials"],
        lec_slots=data["lecture slots"],
        tut_slots=data["tutorial slots"],
        not_compatible=data["not compatible"],
        unwanted=data["unwanted"],
        preferences=data["preferences"],
        pairs=data["pair"],
        partial_assignments=data["partial assignments"],
    )

# Temporary print function for debugging.
def printTimetable(assignment, score) -> None:
    print(f"Eval-value: {score}")

    # TODO: It does not identify component's type here; tried explicitly stating it (check following line), but it still is underlined. Code does run so idk js check it out
    # component: Component
    for component in sorted(assignment.placements, key=str):
        slot = assignment.placements[component]
        print(f"{component.id} : {slot.day}, {slot.start_time}")

"""
python3: start the Python interpreter.
src/main.py: run this script.
inputPath: file to read classes, slots, and rules from.
-- WEIGHTS --
wMinFilled: multiply the penalty for underfilled slots by this weight.
wPref: multiply the penalty for missed time preferences by this weight.
wPair: multiply the penalty for missed pairings by this weight.
wSecDiff: multiply the penalty for sections of the same course sharing a slot by this weight.
-- PENALTIES --
penLectureMin: add this many points for each lecture short of a lecture slot's desired minimum.
penTutoialMin: add this many points for each tutorial short of a tutorial slot's desired minimum.
penNotPaired: add this many points for each requested pair that ends up in different slots.
penSection: add this many points for each pair of lecture sections in the same course placed in the same slot.
"""
def main():
    try:
        # First argument in CLI is the python file itself
        args = checkArgs(sys.argv[1:])
    except ValueError as error:
        print(f"Argument error: {error}", file=sys.stderr)
        print("Usage: python3 src/main.py inputPath wMinFilled wPref wPair wSecDiff penLectureMin penTutorialMin penNotPaired penSection", file=sys.stderr)
        return 2

    try:
        problem = readProblem(args["inputPath"])
        checker = ConstraintChecker(problem)
        checker.validateProblem()
    except (OSError, ValueError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    # TODO: Construct the checker and call validateProblem before either search.
    # Include this in input-error handling; report malformed definitions clearly.
    # Pass this same checker to both stages and the neighbourhood generator.
    # Keep contradictory scheduling requirements distinct from malformed input.
    
    evaluator = Evaluator(
        problem=problem,
        w_minfilled=args["wMinFilled"],
        w_pref=args["wPref"],
        w_pair=args["wPair"],
        w_secdiff=args["wSecDiff"],
        pen_lecturemin=args["penLectureMin"],
        pen_tutorialmin=args["penTutorialMin"],
        pen_notpaired=args["penNotPaired"],
        pen_section=args["penSection"],
    )

    # Time limit for the whole search, like we promised in the proposal (Sec 3 and 8)
    # 60 seconds is our max, so we stop at 55 to leave a few seconds for reading and printing
    # Both searches share this one budget, the timer doesn't restart between them
    searchSeconds = 55
    budget = TimeBudget(searchSeconds)

    # Some impossible inputs (like one lecture more than there are lecture rooms) are obvious
    # from counting, but the OR-tree would only find out after trying every order for 55s
    capacityProblem = checker.findCapacityProblem()

    if capacityProblem is not None:
        print("No feasible timetable exists.", file=sys.stderr)
        print(capacityProblem, file=sys.stderr)
        return 1

    # Random restarts! Small change from our proposal (Sec 5), which only does one run.
    # The hill climber can get stuck on a local optimum (43_original got stuck at 33, best is 30)
    # So we run "OR-tree then hill climb" a few times from different starting timetables
    # and keep the best one. Run 0 is exactly the old program, so we can only get better :)
    # The seed is fixed, so we print the same answer every time (as long as time doesn't run out)
    restartCount = 10
    rng = random.Random(0)

    finalResult: SetResult = None
    ranOutOfTime = False

    for run in range(restartCount + 1):
        if budget.expired():
            ranOutOfTime = True
            break

        # Run 0 uses the normal slot order, every run after that shuffles it
        if run == 0:
            orSearch: ORTreeSearch = ORTreeSearch(problem, checker, budget)
        else:
            orSearch: ORTreeSearch = ORTreeSearch(problem, checker, budget, rng)

        # The separate OrResult class makes it easy to get back the assignment that is valid
        orResult: OrResult = orSearch.search()

        # The OR-tree tries every option, so FAILURE really means no timetable exists
        if orResult.outcome == "FAILURE":
            print("No feasible timetable exists.", file=sys.stderr)
            return 1

        if orResult.outcome == "TIMEOUT":
            ranOutOfTime = True
            break

        hillClimber: SetBasedHillClimb = SetBasedHillClimb(problem, checker, evaluator, budget)
        result: SetResult = hillClimber.search(orResult.assignment)

        if result.outcome == "TIMEOUT":
            ranOutOfTime = True

        # Keep whichever run got the lowest score
        if finalResult is None:
            finalResult = result
        elif result.score < finalResult.score:
            finalResult = result

        # Can't beat a 0, so no point running again
        if finalResult.score == 0:
            break

        if ranOutOfTime:
            break

    if finalResult is None:
        print(
            "Ran out of time before finding a valid timetable.",
            file=sys.stderr,
        )
        return 1

    if ranOutOfTime:
        print(
            "Ran out of time; returning the best timetable found.",
            file=sys.stderr,
        )


    #printTimetable(finalResult.assignment, finalResult.score)

    writer = OutputWriter(problem)
    print(writer.format(finalResult.assignment, finalResult.score))

    return 0

if __name__ == "__main__":
    sys.exit(main())
