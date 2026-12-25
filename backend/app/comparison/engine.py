"""Decides whether a mistake is in the student's thinking, in their code, or in both.

The decision rests on behaviour, not on how the code looks. All three versions run on the
same inputs, so a different but correct solution counts as correct.
"""

from collections.abc import Callable
from itertools import combinations

from ..execution import CodeError, ExecutionResult, Inputs, Program, prepare, run, run_quickly
from ..intent import QUESTIONS, is_valid_expression
from ..problems import Problem
from ..schemas import STEP_NAMES, Ambiguity, IntendedAlgorithm, StepStatus
from .divergence import Trace, find_divergence
from .inputs import test_inputs
from .logic import LINES, LogicError, assumptions, write_c
from .reference import REFERENCES
from .report import ComparisonReport, Finding, Runs, Verdict, VersionRun

# Total interpreter work for one comparison. Code that never ends is slow to run, so
# the search stops early instead of running it hundreds of times.
WORK_LIMIT = 100_000

SUMMARIES: dict[Verdict, str] = {
    "correct": "Your logic and your code both gave the right answer on every input we tried.",
    "conceptual": "Your code does what you described, but the logic itself gives wrong answers.",
    "implementation": "Your logic is right, but your code does something different.",
    "both": "Your logic gives wrong answers, and your code does not follow it either.",
    "explanation_differs": "Your code gave the right answers, but the logic you described "
    "does not.",
    "unclear_explanation": "Some steps of your logic are not clear yet, so it cannot be "
    "compared.",
    "code_cannot_run": "Your code has errors that must be fixed before it can run.",
}

MAX_EXPRESSION = 200

_REPHRASE = "Can you say this step again, as one simple action?"

Behaviour = tuple


def behaviour(result: ExecutionResult) -> Behaviour:
    """What counts as the same result: the numbers printed and any error, not the wording."""
    error = result.runtime_error.code if result.runtime_error else None
    return error, *result.printed_values


class _Version:
    def __init__(self, name: str, source: str, inputs: Inputs):
        self.name, self.source = name, source
        self.program: Program = prepare(source, inputs)
        self.work = 0

    def try_on(self, inputs: Inputs) -> Behaviour:
        result, work = run_quickly(self.program, inputs)
        self.work += work
        return behaviour(result)

    def traced(self, inputs: Inputs) -> VersionRun:
        return VersionRun(source=self.source, result=run(self.program, inputs))


def compare(
    problem: Problem,
    intended: IntendedAlgorithm,
    code: str,
    test_input: Inputs | None = None,
) -> ComparisonReport:
    """Compare a confirmed explanation and C code with the verified solution."""

    def report(verdict: Verdict, **details) -> ComparisonReport:
        return ComparisonReport(
            problem_id=problem.id, verdict=verdict, summary=SUMMARIES[verdict], **details
        )

    names = problem.bind(problem.example)
    reference = REFERENCES[problem.id]
    steps = {name: getattr(intended, name).expression or "" for name in STEP_NAMES}
    # Nothing about the answer is revealed until the student's own logic is complete.
    if questions := _open_questions(problem, intended, steps):
        return report("unclear_explanation", questions=questions)
    try:
        thinking = _Version("intended", write_c(steps), names)
    except LogicError as error:
        return report("unclear_explanation", questions=[_rephrase(error.step)])
    except CodeError as error:
        return report("unclear_explanation", questions=[_rephrase(_step_on(error))])
    try:
        written = _Version("code", code, names)
    except CodeError as error:
        return report("code_cannot_run", code_errors=error.problems)
    expected = _Version("expected", write_c(reference), names)

    # The simplest input on which each pair disagrees
    wrong_logic = wrong_code = code_differs = None
    tested = 0
    for values in [*([test_input] if test_input else []), *test_inputs(problem)]:
        inputs = problem.bind(values)
        right, meant = expected.try_on(inputs), thinking.try_on(inputs)
        tested += 1
        # An input the student chose comes first, so it is used if it shows the mistake.
        wrong_logic = wrong_logic or (values if meant != right else None)
        if not (wrong_code and code_differs):  # otherwise nothing is left to learn
            did = written.try_on(inputs)
            wrong_code = wrong_code or (values if did != right else None)
            code_differs = code_differs or (values if did != meant else None)
        if thinking.work + written.work > WORK_LIMIT:
            break

    if not wrong_logic:
        verdict = "implementation" if wrong_code else "correct"
    elif not wrong_code:
        verdict = "explanation_differs"
    else:
        verdict = "both" if code_differs else "conceptual"

    findings = []
    versions = expected, thinking, written
    if wrong_logic:
        fixes = _steps_to_review(problem, steps, reference, expected, wrong_logic)
        findings.append(_finding("conceptual", problem, versions, wrong_logic, fixes))
    if wrong_code and code_differs:
        findings.append(_finding("implementation", problem, versions, code_differs, []))

    shown = test_input or (findings[0].input if findings else problem.example)
    inputs = problem.bind(shown)
    return report(
        verdict,
        findings=findings,
        runs=Runs(
            input=shown,
            expected=expected.traced(inputs),
            intended=thinking.traced(inputs),
            code=written.traced(inputs),
        ),
        assumptions=assumptions(steps),
        inputs_tested=tested,
    )


def _rephrase(step: str) -> Ambiguity:
    return Ambiguity(step=step, reason="cannot_run", question=_REPHRASE)


def _step_on(error: CodeError) -> str:
    """The step whose line of the generated program has the first error."""
    line = error.problems[0].line
    return next((name for name, place in LINES.items() if place == line), "initialisation")


def _open_questions(
    problem: Problem, intended: IntendedAlgorithm, steps: dict[str, str]
) -> list[Ambiguity]:
    questions = {item.step: item for item in intended.ambiguities}
    for name, text in steps.items():
        if getattr(intended, name).status is StepStatus.missing or not text.strip():
            question = Ambiguity(step=name, reason="not_specified", question=QUESTIONS[name])
        elif len(text) > MAX_EXPRESSION or not is_valid_expression(text, problem.variables):
            question = _rephrase(name)
        else:
            continue
        questions.setdefault(name, question)
    return [questions[name] for name in STEP_NAMES if name in questions]


def _finding(
    kind: str,
    problem: Problem,
    versions: tuple[_Version, _Version, _Version],
    values: Inputs,
    fixes: list[str],
) -> Finding:
    inputs = problem.bind(values)
    array = problem.inputs[0].name
    traces = {
        v.name: Trace(v.name, run(v.program, inputs), v.program.answer, array) for v in versions
    }
    pair = ("expected", "intended") if kind == "conceptual" else ("intended", "code")
    return Finding(
        kind=kind,
        input=values,
        expected_output=traces["expected"].result.output,
        intended_output=traces["intended"].result.output,
        code_output=traces["code"].result.output,
        divergence=find_divergence(traces[pair[0]], traces[pair[1]], len(inputs[array])),
        steps_to_review=fixes,
    )


def _steps_to_review(
    problem: Problem,
    steps: dict[str, str],
    reference: dict[str, str],
    expected: _Version,
    failing: Inputs,
) -> list[str]:
    """The fewest steps that make the logic work when taken from the reference."""
    names = problem.bind(problem.example)
    different = [n for n in STEP_NAMES if steps[n].replace(" ", "") != reference[n].replace(" ", "")]

    def works(chosen: tuple[str, ...]) -> bool:
        try:
            fixed = _Version("intended", write_c(steps | {n: reference[n] for n in chosen}), names)
        except (CodeError, LogicError):
            return False
        agrees: Callable[[Inputs], bool] = lambda values: (
            fixed.try_on(problem.bind(values)) == expected.try_on(problem.bind(values))
        )
        return agrees(failing) and all(map(agrees, test_inputs(problem)))

    for size in (1, 2):
        for chosen in combinations(different, size):
            if works(chosen):
                return list(chosen)
    return []
