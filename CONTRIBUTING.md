# Adding a problem

Most new problems need data only. This page says what to write, and when a new kind of algorithm needs engine code.

## The parts

| Part | File | What it holds |
| --- | --- | --- |
| Catalogue | `backend/app/problems/` | One file for each concept: title, statement, steps, inputs, examples, ideas |
| Families | `backend/app/families.py` | How each kind of algorithm goes through its input |
| Engine registry | `backend/app/comparison/families.py` | For each family: its steps as C, its test inputs and how its mistakes are explained |
| References | `backend/app/comparison/reference.py` | The verified solution. Only `comparison/` may import it |
| Known results | `backend/app/comparison/known_results.py` | Typical wrong outputs of one problem, so a mistake can be named exactly |

The engine asks for a property of the family, such as "is the result a position?", and never for a problem's name.

The families are:

| Family | For | Problems |
| --- | --- | --- |
| `scan` | One loop that keeps the best element | Largest, Smallest |
| `collect` | One loop that builds a total or a count | Sum, Count Even, Count Occurrences |
| `find` | One loop that looks for a position | Linear Search, Last Occurrence |
| `two_best` | One loop that keeps two values | Second-Largest |
| `halving` | A range of a sorted array that gets smaller | Binary Search |
| `sort` | Two loops that reorder the array | Bubble Sort |

## A problem in an existing family

1. **Catalogue.** Add a `Problem` to the file of its concept. Share steps from `problems/steps.py` where the question is the same. No text in it may give the answer: the student and the extraction model see all of it.
2. **Reference.** Add its steps to `REFERENCES`.
3. **Known results** (optional). Without them, mistakes still get a cause, but a more general one. A sentence must describe what was printed and never guess at the reason.
4. **Example.** Add a student with the right idea and one mistake in the code to `frontend/src/fixtures/examples.json`. Set `writtenByHand` until Sarvam has really read the explanation.
5. **Tests.** Add right solutions, common mistakes with words of the expected cause, and mistakes in the thinking to `backend/tests/array_cases.py`, and explanations to `problem_explanations.py`. Every general test then runs on the new problem.
6. **Fixtures.** Delete `frontend/src/fixtures/problems.json` and run `pytest tests/test_replay.py` to write it again.
7. **Read the explanations** for every wrong program. A right verdict with a misleading reason is a bug.
8. **Live check.** `pytest -m live -k "<name>"` uses credits.

The library, search, progress, playback, voice, languages and mistake memory need no change.

`tests/test_extending.py` adds a temporary problem, Count Negative Numbers, with nothing but a `Problem` and its reference, and checks verdicts, causes, playback and the API.

## When a new family is needed

Add a family if any of these is true:

- The steps cannot be written as C by an existing writer in `comparison/logic.py`, such as one loop after another.
- The loop does not go through an array.
- The runs have to be lined up in another way than by element or by round.
- The causes of an existing family would be wrong or misleading for it.

Do not add one because only the wording, the inputs or the typical mistakes differ. Those are data.

A family needs one entry in `families.py`, one in `comparison/families.py` (usually with a writer and an explainer), and one line in `frontend/src/families.ts`. If its code uses C that the interpreter refuses, extend the checker and the interpreter together. A forgotten entry fails in `test_extending.py`, or in the TypeScript build.

## Prepared for next: numbers without an array

Sum from 1 to N, Factorial, Sum of Digits and Reverse a Number are not built. They have an `int` input and no array, and need two families:

| Family | Problems | Loop |
| --- | --- | --- |
| Counting loop | Sum from 1 to N, Factorial | A counter goes from one number to another |
| Digit loop | Sum of Digits, Reverse a Number | The input itself is divided until nothing is left |

Already in place, and tested with a temporary family:

- A problem may have no array, and its inputs are shown as `n = 5`.
- Verdicts, counterexamples and the shared timeline work without an array.
- Steps can have any name, and each starting step names the variable it is about.
- `%`, `/`, `while` and overflow checks are in the interpreter.

Still to build:

- An explainer for each family. The present ones reason about elements that were read or skipped, so they give only general causes here.
- A writer for the digit loop, which changes its own input.
- Playback panels that show variables and rounds in place of an array.
- Input limits that stay inside `int`: 12 is the largest factorial that fits.
- Rules for reading explanations, and live tests of them.
