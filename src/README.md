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
| `core/time_budget.py`         | Shared 55-second search deadline                                             | Shared core               |
| `core/step_budget.py`         | Step counter for repeatable tests                                            | Shared core               |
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

Run the test suite from inside `src` so Python can resolve
the same imports as the scheduler:

```sh
cd src
python -m unittest discover -s tests -v
```

The timing tests take several minutes because they exercise the full deadline.

## Current behavior

- The CLI validates input, runs both search stages, and prints through `OutputWriter`.
- Both stages share one 55-second deadline. A timeout keeps the best complete timetable
  found so far; a timeout before finding one does not prove the problem impossible.
- After the first run, up to ten restarts shuffle the slot order with a fixed seed.
- Tests cover the sample output, hard constraints, scoring, shared tutorials, special
  assessments, swaps between full slots, and timeouts.
- Each supplied pair row counts once, including repeated or reversed rows. This follows
  the proposal's per-request interpretation; overlapping times alone do not count as paired.
- `deltaMove` is not used by the scheduler. Its argument bug is left for live debugging:
  the handler prints a diagnostic to stderr and re-raises the error with its traceback.

## Remaining work

- TODO: Turn the three-lecture example in proposal sections 4.4 and 5.4 into a
  regression test. Preserve the slot order (10:00 before 9:00). Verify the
  initial score of 5, the improving swap to 3, and the move to 2. Check that
  an interrupted scan retains the best valid timetable it has found.
