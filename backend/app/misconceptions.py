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
from .families import FAMILIES
from .problems import Problem, Shape
from .schemas import IntendedAlgorithm

IdeaId = str


@dataclass(frozen=True)
class Idea:
    criterion: str  # when it applies, for Prism
    title: str
    thought: str  # shown to the student, always as a possibility
    question: str  # leads the student to look again, without giving the fix
    # The families it can belong to. A problem can name its own list instead, see `ideas_for`.
    shapes: tuple[Shape, ...] = tuple(FAMILIES)


IDEAS: dict[IdeaId, Idea] = {
    "loop_end": Idea(
        "Mixes up the ways to write the end of a loop: treats i < n-1 as if it still reached "
        "the last index, or i <= n as if it stopped there.",
        "Where the loop ends",
        "`i < n`, `i <= n - 1` and `i < n - 1` look alike, but they do not all stop at the same place.",
        "What is the last value of `i` that your loop uses?",
        ("scan", "collect", "find", "two_best", "sort"),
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
    # A loop that builds up a total or a count.
    "wrong_start": Idea(
        "Starts the total or the count at a number such as 1, or at the first element, although "
        "that is then counted as well.",
        "What the total starts with",
        "You may be starting with something that is already counted, or that was never there.",
        "What should your program print if the loop never ran?",
        ("collect",),
    ),
    "replaces_total": Idea(
        "Stores the new value in the total instead of adding to it, so the earlier elements are "
        "forgotten.",
        "Replacing or adding",
        "An assignment replaces the old value. Nothing is added by itself.",
        "After the second element, where is the first one?",
        ("collect",),
    ),
    "count_or_sum": Idea(
        "Mixes up counting elements with adding up their values.",
        "Counting and adding up",
        "How many there are and how much they add up to are two different questions.",
        "For the array 4, 6, which number do you want to print?",
        ("collect",),
    ),
    # Named by single problems.
    "no_start": Idea(
        "Thinks a new variable in C holds 0 or is empty until something is stored in it.",
        "A variable without a value",
        "You may be expecting a new variable to start at 0 by itself. In C it does not.",
        "What does your variable hold before the first round?",
        (),
    ),
    "leaves_early": Idea(
        "Leaves the loop after the first element that passes the check, although later elements "
        "matter too.",
        "Stopping too soon",
        "You may be ending the work at the first element that passes your check.",
        "Could a later element still change the answer?",
        (),
    ),
    "extra_rule": Idea(
        "Thinks some elements, such as negative numbers or zeros, do not belong in the total.",
        "Which elements count",
        "You may be leaving out elements that the problem did not leave out.",
        "Which elements does the problem ask you to use?",
        (),
    ),
    "remainder": Idea(
        "Is unsure what the remainder of a division by 2 says about a number, or mixes up "
        "remainder and division.",
        "What a remainder says",
        "The `%` operator gives what is left over after a division. The `/` operator does not.",
        "What is left over when 6 is divided by 2, and when 7 is?",
        (),
    ),
    "no_condition": Idea(
        "Counts without checking whether the element should be counted.",
        "Counting without a check",
        "You may be counting every element that the loop visits.",
        "For which elements does your count change?",
        (),
    ),
    "one_is_enough": Idea(
        "Thinks the work is done at the first match, so later matches are not counted.",
        "Only the first match",
        "You may be thinking of a search, which can end at the first match.",
        "What happens to a second match?",
        (),
    ),
    "position_or_count": Idea(
        "Mixes up where the target is with how often it appears.",
        "Position and count",
        "Where a value is and how often it appears are two different answers.",
        "Does your variable say where, or how many?",
        (),
    ),
    "first_or_last": Idea(
        "Ends the search at the first match, or never replaces an earlier match, although a later "
        "one may follow.",
        "The first match or the last",
        "You may be treating the first match that your loop meets as the answer.",
        "Which match does your loop meet first, and which one does it keep?",
        (),
    ),
    "which_way": Idea(
        "Mixes up what the first match means when the array is read from the right and when it is "
        "read from the left.",
        "Reading from the left or the right",
        "What the first match means depends on where your loop starts.",
        "In which direction does your loop go through the array?",
        (),
    ),
    "small_start": Idea(
        "Thinks 0 (or another fixed number) is always a safe starting value, and forgets arrays "
        "where every element is above it.",
        "A fixed starting value",
        "You may be expecting the starting value to be replaced every time.",
        "Can you think of an array where the starting value is never replaced?",
        (),
    ),
    "small_direction": Idea(
        "Mixes up which comparison finds the smallest element, so larger elements win.",
        "Direction of the comparison",
        "You may have read the comparison the other way round.",
        "When the condition is true, which of the two values is bigger?",
        (),
    ),
    "small_no_check": Idea(
        "Replaces the answer without checking whether the new element is really better.",
        "Replacing without checking",
        "You may be expecting the best value to stay by itself.",
        "What happens to the old answer when a larger element comes next?",
        (),
    ),
}


def ideas_for(problem: Problem) -> dict[str, Idea]:
    if problem.ideas is not None:
        return {name: IDEAS[name] for name in problem.ideas}
    return {name: idea for name, idea in IDEAS.items() if problem.shape in idea.shapes}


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
                    for name, idea in ideas_for(problem).items()
                    if not (thinking and name == "slip")  # nothing was typed wrongly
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
