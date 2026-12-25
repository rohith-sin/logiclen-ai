"""Suggests which wrong idea may be behind a mistake, with Sarvam Prism.

The comparison engine has already decided that there is a mistake, and where. Runs cannot
show why the student made it, so Prism picks from a fixed list of common ideas and gives a
probability for each. Its answer never changes the verdict, the cause or the counterexample.
"""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field
from sarvamai import SarvamAI

from .comparison.report import Finding
from .errors import ServiceError, sarvam_errors
from .problems import Problem, Shape
from .schemas import IntendedAlgorithm

IdeaId = Literal[
    "loop_end",
    "counts_from_one",
    "fixed_start",
    "direction",
    "index_or_value",
    "no_check",
    "assign_or_compare",
    "inside_or_after",
    "first_is_enough",
    "slip",
    "keeps_looking",
    "one_miss",
    "old_best",
    "equal_counts",
    "one_left",
    "middle_again",
    "wrong_half",
    "one_round",
    "overwrites",
    "sort_direction",
    "neighbour",
]


@dataclass(frozen=True)
class Idea:
    criterion: str  # when it applies, for Prism
    title: str
    thought: str  # shown to the student, always as a possibility
    question: str  # leads the student to look again, without giving the fix
    shapes: tuple[Shape, ...] = ("scan", "find", "two_best", "halving", "sort")


IDEAS: dict[IdeaId, Idea] = {
    "loop_end": Idea(
        "Mixes up the ways to write the end of a loop: treats i < n-1 as if it still reached "
        "the last index, or i <= n as if it stopped there.",
        "Where the loop ends",
        "`i < n`, `i <= n - 1` and `i < n - 1` look alike, but they do not all stop at the same place.",
        "What is the last value of `i` that your loop uses?",
        ("scan", "find", "two_best", "sort"),
    ),
    "counts_from_one": Idea(
        "Thinks array positions start at 1, so index 0 is left out or index n is treated as "
        "the last element.",
        "Counting from 1",
        "You may be counting positions from 1. In C, the first element is at index 0.",
        "Which index holds the first element, and which holds the last?",
    ),
    "fixed_start": Idea(
        "Thinks 0 (or another fixed number) is always a safe starting value, and forgets "
        "arrays where every element is smaller than it.",
        "A fixed starting value",
        "You may be expecting the starting value to be replaced every time.",
        "Can you think of an array where the starting value is never replaced?",
        ("scan", "two_best"),
    ),
    "direction": Idea(
        "Mixes up which comparison finds the largest element, so smaller elements win.",
        "Direction of the comparison",
        "You may have read the comparison the other way round.",
        "When the condition is true, which of the two values is bigger?",
        ("scan", "two_best"),
    ),
    "index_or_value": Idea(
        "Mixes up the position of an element and the value stored there.",
        "Index and value",
        "The index says where an element is. The value is what is stored there.",
        "Does your variable hold a position, or an element?",
        ("scan", "find", "halving"),
    ),
    "no_check": Idea(
        "Replaces the answer without checking whether the new element is really better.",
        "Replacing without checking",
        "You may be expecting the best value to stay by itself.",
        "What happens to the old answer when a smaller element comes next?",
        ("scan", "two_best"),
    ),
    "assign_or_compare": Idea(
        "Mixes up = , which stores a value, and a comparison such as == or >.",
        "Storing and comparing",
        "A single = stores a value. It does not compare.",
        "Does your condition compare two values, or change one of them?",
    ),
    "inside_or_after": Idea(
        "Is unsure which statements repeat inside the loop and which run once after it.",
        "Inside or after the loop",
        "You may be expecting a line to run once, but it is part of the loop.",
        "How many times does that line run?",
    ),
    "first_is_enough": Idea(
        "Thinks the search is over at the first improvement, and leaves the loop early.",
        "Stopping too soon",
        "You may be treating the first better element as the final answer.",
        "Could a later element still change the answer?",
        ("scan", "two_best"),
    ),
    "slip": Idea(
        "Shows no wrong idea: the explanation is sound and the code only has a typing slip.",
        "Perhaps only a slip",
        "Your explanation does not show a wrong idea here, so this may be a typing slip.",
        "Does that line say what you explained?",
    ),
    "keeps_looking": Idea(
        "Expects the loop to stop by itself after a match, or thinks later matches do not matter.",
        "What happens after a match",
        "You may be expecting the search to end by itself when it finds the target.",
        "What does your loop do in the round after a match?",
        ("find",),
    ),
    "one_miss": Idea(
        "Thinks one element that does not match already shows that the target is not in the array.",
        "One miss is not the end",
        "You may be deciding that the target is missing as soon as one element does not match.",
        "When can you be sure that the target is not in the array?",
        ("find",),
    ),
    "old_best": Idea(
        "Forgets that the old largest value matters when a larger one arrives, or changes the two "
        "variables in an order that overwrites it.",
        "The old largest value",
        "You may be replacing the largest value without thinking about the one it had before.",
        "When a new largest value comes, what was the old one worth?",
        ("two_best",),
    ),
    "equal_counts": Idea(
        "Treats another copy of the largest value as the second largest, although only different "
        "values count.",
        "Equal values",
        "You may be counting the same value twice.",
        "What does your check do with an element that equals the largest?",
        ("two_best",),
    ),
    "one_left": Idea(
        "Thinks the search is over when low and high meet, although one element is still unchecked.",
        "The last element left",
        "When the two ends meet, there is still one element between them.",
        "How many elements are left when the low and high index are equal?",
        ("halving",),
    ),
    "middle_again": Idea(
        "Keeps the middle element in the range after it was checked, so the range can stop "
        "getting smaller.",
        "Checking the middle twice",
        "You may be keeping an element in the search that has already been checked.",
        "Does the range get smaller in every round, even when it holds two elements?",
        ("halving",),
    ),
    "wrong_half": Idea(
        "Mixes up which half can still hold the target.",
        "Which half to keep",
        "You may have mixed up the two halves.",
        "If the middle element is smaller than the target, where can the target be?",
        ("halving",),
    ),
    "one_round": Idea(
        "Thinks fewer rounds over the array are enough to sort it.",
        "How many rounds it takes",
        "One round moves only some values to their place.",
        "How far can the smallest value move in one round, if it starts at the end?",
        ("sort",),
    ),
    "overwrites": Idea(
        "Thinks two assignments are enough to swap two values, although the first one overwrites "
        "a value that is still needed.",
        "Losing a value in a swap",
        "An assignment replaces the old value, and it cannot be read again afterwards.",
        "After the first assignment of your swap, where is the old value?",
        ("sort",),
    ),
    "sort_direction": Idea(
        "Mixes up which of two neighbours has to come first.",
        "Direction of the comparison",
        "You may have read the comparison the other way round.",
        "After a swap, is the smaller value on the left or on the right?",
        ("sort",),
    ),
    "neighbour": Idea(
        "Forgets that a[j + 1] reaches one element further than j.",
        "The neighbour of the last element",
        "Your loop uses `j`, but the comparison also reads the element after it.",
        "For the last value of `j`, which index is `j + 1`?",
        ("sort",),
    ),
}

# Prism's probabilities are calibrated, so they can be used as they are.
LIKELY = 0.75  # one idea stands out
POSSIBLE = 0.4  # below this, nothing is suggested
SECOND = 0.15  # when no idea stands out, the next one is shown too


class Suggestion(BaseModel):
    idea: IdeaId
    title: str
    thought: str
    question: str
    probability: float


class MistakeIdeas(BaseModel):
    kind: Literal["conceptual", "implementation"]
    likely: bool = Field(description="One idea stands out. Otherwise they are only possible.")
    suggestions: list[Suggestion] = Field(description="At most two. Empty if Prism is unsure.")


class Misconceptions(BaseModel):
    mistakes: list[MistakeIdeas]
    model: str


def suggest(kind: str, probabilities: dict[str, float]) -> MistakeIdeas:
    ranked = sorted(probabilities.items(), key=lambda item: -item[1])
    likely = ranked[0][1] >= LIKELY
    chosen = []
    if ranked[0][1] >= POSSIBLE:
        chosen = ranked[:1] if likely else [ranked[0]] + [r for r in ranked[1:2] if r[1] >= SECOND]
    return MistakeIdeas(
        kind=kind,
        likely=likely,
        suggestions=[
            Suggestion(
                idea=name,
                title=IDEAS[name].title,
                thought=IDEAS[name].thought,
                question=IDEAS[name].question,
                probability=round(probability, 4),
            )
            for name, probability in chosen
        ],
    )


class Classifier:
    def __init__(self, client: SarvamAI, model: str, timeout: float = 30):
        self._client = client
        self._model = model
        self._timeout = timeout

    def classify(
        self,
        problem: Problem,
        explanation: str,
        logic: IntendedAlgorithm,
        code: str,
        findings: list[Finding],
    ) -> Misconceptions:
        steps = {
            name: step["expression"]
            for name, step in logic.model_dump(exclude={"ambiguities"}).items()
        }
        questions = {}
        for finding in findings:
            thinking = finding.kind == "conceptual"
            questions[finding.kind] = {
                "type": "choice",
                "instructions": {
                    "question": "Which misunderstanding best explains this mistake?",
                    "mistake_is_in": "the student's explanation" if thinking else "the student's code",
                    "what_goes_wrong": finding.explanation.cause,
                    "part_responsible": finding.explanation.expression,
                },
                "criteria": {
                    name: idea.criterion
                    for name, idea in IDEAS.items()
                    if problem.shape in idea.shapes
                    and not (thinking and name == "slip")  # nothing was typed wrongly
                },
            }
        with sarvam_errors("classification"):
            result = self._client.decisions.create(
                model=self._model,
                state={
                    "problem": problem.statement,
                    "student_explanation": explanation,
                    "logic_the_student_confirmed": steps,
                    "student_code": code,
                },
                questions=questions,
                request_options={"timeout_in_seconds": self._timeout, "max_retries": 1},
            )
        mistakes = []
        for finding in findings:
            answer = result.answers.get(finding.kind)
            probabilities = getattr(answer, "probabilities", None) or {}
            known = {k: v for k, v in probabilities.items() if k in questions[finding.kind]["criteria"]}
            if not known:
                raise ServiceError(
                    502, "The classification service gave no usable answer.", "service_failed"
                )
            mistakes.append(suggest(finding.kind, known))
        return Misconceptions(mistakes=mistakes, model=self._model)
