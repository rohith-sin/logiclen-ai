"""Steps that many problems share. Notes are for the extraction model, questions for the student."""

from .model import StepSpec


def step(name, label, question, kind, note, optional=False, about=None) -> StepSpec:
    return StepSpec(
        name=name, label=label, question=question, kind=kind, note=note, optional=optional,
        about=about,
    )


LOOP_START = step(
    "loop_start", "Loop starts at", "Which index does your loop visit first?", "assign",
    'the first index the loop visits, only as "i = ..."; visiting every element determines it',
    about="i",
)  # fmt: skip
LOOP_END = step(
    "loop_end_condition", "Loop runs while", "When exactly does your loop stop?", "condition",
    'the condition for continuing the loop, as "i < ..." or "i <= ..."',
)  # fmt: skip
NOT_FOUND = step(
    "not_found", "If it is never found",
    "What do you print if the target is not there, and when exactly do you print it?", "action",
    'what is printed when the target is not in the array, as "print(...)". If the answer variable '
    'starts with a value before the loop, that value is it: "pos starts as 5" is "pos = 5". '
    'Quote the words that give the value, not the words that print the variable at the end',
)  # fmt: skip
PRINTED = step(
    "output", "At the end", "What does your program print or return at the end?", "action",
    'what is printed or returned at the end, as "print(...)"',
)  # fmt: skip
COUNT_STARTS = step(
    "initialisation", "Before the loop",
    "What value does your count have before the loop starts?", "assign",
    'the value the count starts with, as "count = ..."', about="count",
)  # fmt: skip
COUNT_CHANGES = step(
    "update", "If true, do", "What exactly changes when that condition is true?", "action",
    "what is assigned when the test succeeds",
)  # fmt: skip
FOUND = step(
    "update", "If true, do", "What do you do when that condition is true?",
    "action",
    'what is printed, returned or stored when the test succeeds, as "print(...)" '
    'or "pos = ..."',
)  # fmt: skip
AFTER_MATCH = step(
    "after_match", "After a match",
    "After a match, does your loop stop or go on to the next element?",
    "choice",
    '"stop" if the student says the loop or program ends after a match (stop, '
    'break, return, exit); "continue" if they say it goes on, such as "continue with the '
    'next element" or "until the end". Printing or storing alone '
    "does not say which, so then it is missing",
)  # fmt: skip
