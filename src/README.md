# Timetable source

Proposal A starts in `main.py`. Follow `readProblem` to see how input rows
become a `ProblemInst`, then follow `orSearch.search()` to see how the first
complete, valid assignment is built. The handoff is
`hillClimber.search(orResult.assignment)`. The hill climber checks moves and
swaps against the same hard constraints and accepts a strictly lower score.

## Layout and ownership

| Path                          | Responsibility                                                                | Owner role                |
| ---                           | ---                                                                           | ---                       |
| `main.py`                     | Connect parsing, searches, and output                                         | Pipeline integration      |
| `model/`                      | Slots, components, domains, conflict graph, input parsing, 851/913 bookings   | Parser owner              |
| `core/assignment.py`          | Timetable assignments and slot counters                                       | Shared core               |
| `core/constraint_checker.py`  | `canAssign`, `legalSlots`, `isValid`                                          | Checker owner             |
| `core/evaluator.py`           | `eval`, `deltaMove`                                                           | Evaluator owner           |
| `core/step_budget.py`         | Current work limit shared by both searches                                    | Shared core               |
| `ortree/`                     | OR-tree nodes, feasibility search, results                                    | OR-tree owner             |
| `setbased/`                   | Extension rules, moves, swaps, neighbourhood, hill climbing, results          | Set-based owner           |
| `output/`                     | Final timetable output                                                        | Pipeline integration      |
| `tests/`                      | Component tests and end-to-end pipeline tests                                 | Respective module owners  |
| `inputs/`                     | Course sample input files, including `input.txt`                              | Parser owner              |

`genetic_algorithm.py` remains at this directory's root and is unchanged.

## Running

From the repository root, run the course sample:

```sh
python src/main.py src/inputs/input.txt 1 0 1 0 10 10 10 10
```

Expect `Eval-value: 20` and eight placements. The first four numbers weight
minimum occupancy, preferences, pairing, and section conflicts. The final four
are the per-violation penalties for lecture minimums, tutorial minimums,
missed pairs, and section conflicts. Individual preference penalties come from
the input file.

Run the existing full-slot swap test from inside `src` so Python can resolve
the same imports as the scheduler:

```sh
cd src
python -m unittest discover -s tests -v
```

## Remaining work for Proposal A

- TODO: Add a CLI test for the sample above. Check the exit status, score, and
  that each of the eight expected identifiers appears exactly once.
- TODO: Turn the three-lecture example in proposal sections 4.4 and 5.4 into a
  regression test. Preserve the slot order (10:00 before 9:00). Verify the
  initial score of 5, the improving swap to 3, and the move to 2. Check that
  an interrupted scan retains the best valid timetable it has found.
- TODO: Add small accepted and rejected cases for the hard rules before
  removing the old domain and conflict builders. Include Friday lab overlaps,
  fixed and unwanted slots, and the 851/913 assessments competing for capacity.
- TODO: Implement the shared elapsed-time deadline described in `main.py`.
  Exercise expiry both before a feasible timetable and during improvement.
- TODO: Connect `OutputWriter.format` to the CLI after testing a shared tutorial
  linked to two lectures. Emit one placement for it and include generated
  assessments in the output.
