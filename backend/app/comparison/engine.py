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
from .explain import Outcome, explain
from .inputs import test_inputs
from .logic import LINES, LogicError, assumptions, write_c
from .reference import REFERENCES
from .report import ComparisonReport, Finding, Runs, Tally, Verdict, VersionRun

# Total interpreter work for one comparison. Code that never ends is slow to run, so
# the search stops early instead of running it hundreds of times.
WORK_LIMIT = 100_000

# Once both of a program's mistakes are found, it is run on more inputs only to count them.
COUNTING_LIMIT = WORK_LIMIT // 2

SUMMARIES: dict[Verdict, str] = {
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


def _summary(verdict: Verdict, logic: Tally, code: Tally) -> str:
    """Only what was tested. Passing every test is not a proof."""

    def passed(tally: Tally) -> str:
        return f"passed all {tally.tested} tested inputs"

    def failed(tally: Tally) -> str:
        return f"failed {tally.tested - tally.passed} of {tally.tested} tested inputs"

    lost = code.tested - code.passed
    code_failed = (
        f"failed {lost} of them"
        if code.tested == logic.tested
        else f"failed {lost} of the {code.tested} it was run on"
    )

    return {
        "correct": f"Your intended logic and your code both {passed(logic)}.",
        "conceptual": f"Your intended logic {failed(logic)}, and your code follows it.",
        "implementation": f"Your intended logic {passed(logic)}, but your code {code_failed}.",
        "both": f"Your intended logic {failed(logic)}, and your code does not follow it.",
        "explanation_differs": f"Your code {passed(code)}, but the logic you described "
        f"{failed(logic)}.",
    }[verdict]


def compare(
    problem: Problem,
    intended: IntendedAlgorithm,
    code: str,
    test_input: Inputs | None = None,
) -> ComparisonReport:
    """Compare a confirmed explanation and C code with the verified solution."""

    def report(verdict: Verdict, **details) -> ComparisonReport:
        details.setdefault("summary", SUMMARIES.get(verdict))
        return ComparisonReport(problem_id=problem.id, verdict=verdict, **details)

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

    # The simplest input on which each pair disagrees. For a mistake in the code, the best
    # input is one that the student's own logic gets right.
    wrong_logic = wrong_code = code_differs = code_wrong_too = only_code_wrong = None
    array = problem.inputs[0].name
    tried: list[tuple[list[int], Behaviour, Behaviour, Behaviour | None]] = []
    for values in [*([test_input] if test_input else []), *test_inputs(problem)]:
        inputs = problem.bind(values)
        right, meant = expected.try_on(inputs), thinking.try_on(inputs)
        # An input the student chose comes first, so it is used if it shows the mistake.
        wrong_logic = wrong_logic or (values if meant != right else None)
        did = None
        if not (wrong_code and code_differs) or written.work < COUNTING_LIMIT:
            did = written.try_on(inputs)
            wrong_code = wrong_code or (values if did != right else None)
            code_differs = code_differs or (values if did != meant else None)
            if did not in (meant, right):
                code_wrong_too = code_wrong_too or values
                if meant == right:
                    only_code_wrong = only_code_wrong or values
        tried.append((values[array], right, meant, did))
        if thinking.work + written.work > WORK_LIMIT:
            break

    if not wrong_logic:
        verdict = "implementation" if wrong_code else "correct"
    elif not wrong_code:
        verdict = "explanation_differs"
    else:
        verdict = "both" if code_differs else "conceptual"

    logic_tally = Tally(passed=sum(m == r for _, r, m, _ in tried), tested=len(tried))
    ran = [(a, r, m, d) for a, r, m, d in tried if d is not None]
    code_tally = Tally(passed=sum(d == r for _, r, _, d in ran), tested=len(ran))

    findings = []
    versions = expected, thinking, written
    if wrong_logic:
        fixes = _steps_to_review(problem, steps, reference, expected, wrong_logic)
        findings.append(_finding("conceptual", problem, versions, wrong_logic, fixes, [
            Outcome(a, r, r, m) for a, r, m, _ in tried
        ]))
    if wrong_code and code_differs:
        shows_code = only_code_wrong or code_wrong_too or code_differs
        if test_input and code_wrong_too is test_input:
            shows_code = test_input
        findings.append(_finding("implementation", problem, versions, shows_code, [], [
            Outcome(a, r, m, d) for a, r, m, d in ran
        ]))

    shown = test_input or (findings[0].input if findings else problem.example)
    inputs = problem.bind(shown)
    return report(
        verdict,
        summary=_summary(verdict, logic_tally, code_tally),
        findings=findings,
        runs=Runs(
            input=shown,
            expected=expected.traced(inputs),
            intended=thinking.traced(inputs),
            code=written.traced(inputs),
        ),
        assumptions=assumptions(steps),
        inputs_tested=len(tried),
        intended_tally=logic_tally,
        code_tally=code_tally,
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
    outcomes: list[Outcome],
) -> Finding:
    array = problem.inputs[0].name

    def trace(version: _Version, values: Inputs) -> Trace:
        result = run(version.program, problem.bind(values))
        return Trace(version.name, result, version.program.answer, array)

    traces = {v.name: trace(v, values) for v in versions}
    pair = ("expected", "intended") if kind == "conceptual" else ("intended", "code")
    baseline, other = (v for name in pair for v in versions if v.name == name)
    split = find_divergence(traces[pair[0]], traces[pair[1]], len(values[array]))
    return Finding(
        kind=kind,
        input=values,
        expected_output=traces["expected"].result.output,
        intended_output=traces["intended"].result.output,
        code_output=traces["code"].result.output,
        divergence=split,
        explanation=explain(
            traces[pair[0]],
            traces[pair[1]],
            split,
            values[array],
            outcomes,
            probe=lambda a: (trace(baseline, {array: a}), trace(other, {array: a})),
        ),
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
