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
]


@dataclass(frozen=True)
class Idea:
    criterion: str  # when it applies, for Prism
    title: str
    thought: str  # shown to the student, always as a possibility
    question: str  # leads the student to look again, without giving the fix


IDEAS: dict[IdeaId, Idea] = {
    "loop_end": Idea(
        "Mixes up the ways to write the end of a loop: treats i < n-1 as if it still reached "
        "the last index, or i <= n as if it stopped there.",
        "Where the loop ends",
        "`i < n`, `i <= n - 1` and `i < n - 1` look alike, but they do not all stop at the same place.",
        "What is the last value of `i` that your loop uses?",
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
    ),
    "direction": Idea(
        "Mixes up which comparison finds the largest element, so smaller elements win.",
        "Direction of the comparison",
        "You may have read the comparison the other way round.",
        "When the condition is true, which of the two values is bigger?",
    ),
    "index_or_value": Idea(
        "Mixes up the position of an element and the value stored there.",
        "Index and value",
        "The index says where an element is. The value is what is stored there.",
        "Does your variable hold a position, or an element?",
    ),
    "no_check": Idea(
        "Replaces the answer without checking whether the new element is really better.",
        "Replacing without checking",
        "You may be expecting the best value to stay by itself.",
        "What happens to the old answer when a smaller element comes next?",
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
    ),
    "slip": Idea(
        "Shows no wrong idea: the explanation is sound and the code only has a typing slip.",
        "Perhaps only a slip",
        "Your explanation does not show a wrong idea here, so this may be a typing slip.",
        "Does that line say what you explained?",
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
        statement: str,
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
                    if not (thinking and name == "slip")  # nothing was typed wrongly
                },
            }
        with sarvam_errors("classification"):
            result = self._client.decisions.create(
                model=self._model,
                state={
                    "problem": statement,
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
