"""The kinds of algorithm that LogicLens understands.

A family says how an algorithm goes through its input. Every problem names one as its `shape`.
Code elsewhere asks for a property of the family and never for its name, so a new family does
not need changes in many files. How its steps become C, which inputs test it and how its
mistakes are explained is registered in `comparison/families.py`.
"""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Family:
    about: str
    # Runs are lined up by the array element they handle, or by the round of the loop.
    matched_by: Literal["element", "round"] = "element"
    # A "position" is an index of the array, or a number such as -1 when nothing is found.
    result: Literal["value", "position", "array"] = "value"
    # Extra rules for the extraction model. None of them says what a right solution does.
    reading_rules: str = ""
    # The worked example in the prompt. It must never be one of the family's own problems.
    prompt_example: Literal["count", "product"] = "product"
    # Shows the smallest int by its name, for problems whose input cannot hold it.
    names_int_min: bool = False


FAMILIES: dict[str, Family] = {
    "scan": Family(
        "One loop over the array that keeps the best element so far.",
        reading_rules="""\
"the largest possible number" is INT_MAX. "the first element" is a[0].""",
    ),
    "collect": Family(
        "One loop over the array that builds up a total or a count.",
        reading_rules="""\
"add x to y" is y = y + x. "increase y by 1" and "y ni okati penchu" are y = y + 1. "put x in y" is \
y = x: never turn it into an addition. A student who only says "count them" or "find the total" has \
not said what changes for each element: then update is missing.""",
    ),
    "find": Family(
        "One loop that looks for a value and gives its position.",
        result="position",
        prompt_example="count",
        reading_rules="""\
not_found: if the student prints it inside the loop, for every element that does not match, \
write "else print(...)". If they say "else print ..." without saying whether that happens for \
each element or once at the end, give both readings in alternative_readings: "else print(...)" \
and "print(...)".""",
    ),
    "two_best": Family(
        "One loop that keeps the two best values.",
        prompt_example="count",
        names_int_min=True,
        reading_rules="""\
comparison and update are about the largest value. second_comparison and second_update are \
about the second-largest value. If only one check is described, the other steps are missing.""",
    ),
    "halving": Family(
        "Keeps a range of a sorted array and halves it.",
        matched_by="round",
        result="position",
        prompt_example="count",
        reading_rules="""\
If one sentence tells what happens when the target is larger or smaller than the middle \
element, the first such test is direction and its action is direction_true. The action of the \
opposite case is direction_false. "Search the right half" or "go left" does not say what low \
or high becomes: that action is missing.""",
    ),
    "sort": Family(
        "Two loops that change the order of the array.",
        matched_by="round",
        result="array",
        prompt_example="count",
        reading_rules="""\
"swap them" or "swap a[j] and a[j+1]" is swap(a[j], a[j+1]). "Compare neighbours" or "adjacent \
elements" means a[j] and a[j+1], but says nothing about the operator. If the student only says \
"repeat for all elements" for the outer loop, that is 0 to i < n.""",
    ),
}
