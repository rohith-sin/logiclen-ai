"""Problem catalogue.

`steps` lists what a student has to explain, with the question asked when a step is missing.
`variables` fixes the names used in extracted expressions so that the expected, intended and
implemented logic can later be compared and executed side by side.

Reference algorithms are deliberately not kept here: this data goes into the extraction
prompt and to the browser, and neither may contain the answer.
"""

from typing import Literal

from pydantic import BaseModel, Field

INT_MIN, INT_MAX = -(2**31), 2**31 - 1

# How the algorithm goes through the array. The comparison treats each shape differently.
Shape = Literal["scan", "find", "two_best", "halving", "sort"]


class InputSpec(BaseModel):
    """A value that is already declared when the student's code starts."""

    name: str
    kind: Literal["array", "int"]
    length_name: str | None = None  # the variable that holds the array's length
    max_length: int = 30
    smallest: int = INT_MIN
    largest: int = INT_MAX
    increasing: bool = False  # sorted, and no value twice


class StepSpec(BaseModel):
    """One thing the student has to explain."""

    name: str
    label: str
    question: str = Field(description="Asked when the step is missing. Never hints at the answer.")
    kind: Literal["assign", "condition", "action", "choice"] = Field(exclude=True)
    note: str = Field(exclude=True, description="What the extraction model is told.")
    optional: bool = False


class Example(BaseModel):
    input: dict[str, int | list[int]]
    output: str
    note: str | None = None


class Problem(BaseModel):
    id: str
    title: str
    statement: str
    constraints: list[str]
    difficulty: Literal["Easy", "Medium", "Hard"]
    topics: list[str]
    shape: Shape
    variables: dict[str, str]
    steps: list[StepSpec]
    inputs: list[InputSpec]
    example: dict[str, int | list[int]]
    example_output: str
    more_examples: list[Example] = []

    @property
    def step_names(self) -> tuple[str, ...]:
        return tuple(step.name for step in self.steps)

    @property
    def array(self) -> str:
        return next(spec.name for spec in self.inputs if spec.kind == "array")

    def question(self, step: str) -> str:
        return next(spec.question for spec in self.steps if spec.name == step)

    def bind(self, values: dict[str, int | list[int]]) -> dict[str, int | list[int]]:
        """Check a test input and return every variable the code starts with."""
        names = [spec.name for spec in self.inputs]
        if set(values) != set(names):
            raise ValueError(f"The input must have exactly these values: {', '.join(names)}.")
        bound: dict[str, int | list[int]] = {}
        for spec in self.inputs:
            value = values[spec.name]
            if isinstance(value, list) != (spec.kind == "array"):
                kind = "a list of integers" if spec.kind == "array" else "an integer"
                raise ValueError(f"{spec.name} must be {kind}.")
            items = value if isinstance(value, list) else [value]
            if not 1 <= len(items) <= spec.max_length:
                raise ValueError(f"{spec.name} must have 1 to {spec.max_length} elements.")
            if any(not spec.smallest <= item <= spec.largest for item in items):
                if (spec.smallest, spec.largest) == (INT_MIN, INT_MAX):
                    raise ValueError(f"The values in {spec.name} must fit in a C int.")
                raise ValueError(
                    f"The values in {spec.name} must be from {spec.smallest} to {spec.largest}."
                )
            if spec.increasing and any(x >= y for x, y in zip(items, items[1:])):
                raise ValueError(f"{spec.name} must be sorted, with no value twice.")
            bound[spec.name] = value
            if spec.length_name:
                bound[spec.length_name] = len(items)
        return bound


def _step(name, label, question, kind, note, optional=False) -> StepSpec:
    return StepSpec(
        name=name, label=label, question=question, kind=kind, note=note, optional=optional
    )


_LOOP_START = _step(
    "loop_start", "Loop starts at", "Which index does your loop visit first?", "assign",
    'the first index the loop visits, only as "i = ..."; visiting every element determines it',
)  # fmt: skip
_LOOP_END = _step(
    "loop_end_condition", "Loop runs while", "When exactly does your loop stop?", "condition",
    'the condition for continuing the loop, as "i < ..." or "i <= ..."',
)  # fmt: skip
_NOT_FOUND = _step(
    "not_found", "If it is never found",
    "What do you print if the target is not there, and when exactly do you print it?", "action",
    'what is printed when the target is not in the array, as "print(...)". If the answer variable '
    'starts with a value before the loop, that value is it: "pos starts as 5" is "pos = 5". '
    'Quote the words that give the value, not the words that print the variable at the end',
)  # fmt: skip

PROBLEMS: dict[str, Problem] = {
    p.id: p
    for p in [
        Problem(
            id="largest-element",
            title="Largest Element in an Array",
            statement="Given an array of n integers (n >= 1), print its largest element.",
            constraints=["1 to 30 elements", "Values can be negative"],
            difficulty="Easy",
            topics=["Arrays", "Loops"],
            shape="scan",
            variables={
                "a": "the input array, indexed from 0",
                "n": "the number of elements",
                "i": "the loop index",
                "max": "the variable the student uses to hold the answer so far",
            },
            # The extraction prompt for this problem is written out in intent.py.
            steps=[
                _step(
                    "initialisation", "Before the loop",
                    "What value does your answer variable have before the loop starts?",
                    "assign", "the value the answer variable starts with",
                ),
                _LOOP_START,
                _LOOP_END,
                _step(
                    "comparison", "Each time, check",
                    "What exact condition do you check for each element?",
                    "condition", "the test made on each element, with its operator",
                ),
                _step(
                    "update", "If true, do", "What do you change when that condition is true?",
                    "action", "what is assigned when the test succeeds",
                ),
                _step(
                    "output", "At the end",
                    "What does your program print or return at the end?",
                    "action", 'what is printed or returned at the end, as "print(...)"',
                ),
            ],
            inputs=[InputSpec(name="a", kind="array", length_name="n")],
            example={"a": [3, 5, 2, 9]},
            example_output="9",
            more_examples=[
                Example(input={"a": [-7, -3, -9]}, output="-3", note="Every value is negative."),
            ],
        ),
        Problem(
            id="linear-search",
            title="Linear Search",
            statement="Given an array of n integers and a target, print the index of the first "
            "element that equals the target. Print -1 if the target is not in the array.",
            constraints=[
                "1 to 30 elements, in any order",
                "Indexes start at 0",
                "If the target appears more than once, the answer is its first index",
            ],
            difficulty="Easy",
            topics=["Arrays", "Searching"],
            shape="find",
            variables={
                "a": "the input array, indexed from 0",
                "n": "the number of elements",
                "target": "the value to look for",
                "i": "the loop index",
                "pos": "the variable that holds the answer, if the student uses one",
            },
            steps=[
                _LOOP_START,
                _LOOP_END,
                _step(
                    "comparison", "Each time, check",
                    "What exact condition do you check for each element?",
                    "condition", "the test made on each element, with its operator",
                ),
                _step(
                    "update", "If true, do", "What do you do when that condition is true?",
                    "action",
                    'what is printed, returned or stored when the test succeeds, as "print(...)" '
                    'or "pos = ..."',
                ),
                _step(
                    "after_match", "After a match",
                    "After a match, does your loop stop or go on to the next element?",
                    "choice",
                    '"stop" if the student says the loop or program ends after a match (stop, '
                    'break, return, exit); "continue" if they say it goes on, such as "continue with the '
                    'next element" or "until the end". Printing or storing alone '
                    "does not say which, so then it is missing",
                ),
                _NOT_FOUND,
            ],
            inputs=[
                InputSpec(name="a", kind="array", length_name="n"),
                InputSpec(name="target", kind="int"),
            ],
            example={"a": [7, 3, 9, 3], "target": 3},
            example_output="1",
            more_examples=[
                Example(input={"a": [4, 8, 6], "target": 5}, output="-1", note="5 is not there."),
            ],
        ),
        Problem(
            id="second-largest",
            title="Second-Largest Distinct Element",
            statement="Given an array of n integers, print the second-largest different value. "
            "Go through the array once, keeping the two best values. Print -1 if there is no "
            "second value.",
            constraints=[
                "1 to 30 elements, each from -1000 to 1000",
                "Equal values count once: for 9, 9, 7 the answer is 7",
                "If every element is the same, print -1",
            ],
            difficulty="Medium",
            topics=["Arrays", "Loops"],
            shape="two_best",
            variables={
                "a": "the input array, indexed from 0",
                "n": "the number of elements",
                "i": "the loop index",
                "max": "the variable that holds the largest value so far",
                "second": "the variable that holds the second-largest value so far",
            },
            steps=[
                _step(
                    "initialisation", "Largest starts as",
                    "What value does your variable for the largest have before the loop?",
                    "assign", 'the value the largest starts with, as "max = ..."',
                ),
                _step(
                    "second_start", "Second starts as",
                    "What value does your variable for the second largest have before the loop?",
                    "assign", 'the value the second largest starts with, as "second = ..."',
                ),
                _LOOP_START,
                _LOOP_END,
                _step(
                    "comparison", "First check",
                    "What exact condition do you check first for each element?",
                    "condition", "the first test made on each element, about the largest",
                ),
                _step(
                    "update", "If true, do",
                    "What do you change when that first condition is true, and in what order?",
                    "action",
                    "everything that is assigned when the first test succeeds, in the order the "
                    'student gives, separated by commas, such as "x = ..., y = ..."',
                ),
                _step(
                    "second_comparison", "Otherwise, check",
                    "If the first condition is false, what exact condition do you check next?",
                    "condition",
                    "the other test, about the second largest, with every part the student gives, "
                    "joined with && or ||. Leave out any part that is not said",
                ),
                _step(
                    "second_update", "If that is true, do",
                    "What do you change when the second condition is true?",
                    "action", "what is assigned when the second test succeeds",
                ),
                _step(
                    "output", "At the end",
                    "What does your program print at the end?",
                    "action", 'what is printed at the end when there is an answer, as "print(...)"',
                ),
                _step(
                    "not_found", "If there is no second",
                    "What do you print when there is no second value?",
                    "action", 'what is printed when there is no second value, as "print(...)"',
                ),
            ],
            inputs=[
                InputSpec(name="a", kind="array", length_name="n", smallest=-1000, largest=1000)
            ],
            example={"a": [6, 9, 2, 9]},
            example_output="6",
            more_examples=[
                Example(input={"a": [5, 5, 5]}, output="-1", note="There is only one value."),
            ],
        ),
        Problem(
            id="binary-search",
            title="Binary Search",
            statement="Given a sorted array of n different integers and a target, use binary "
            "search to print the index of the target. Print -1 if it is not in the array.",
            constraints=[
                "1 to 30 elements, sorted from smallest to largest",
                "No value appears twice, so there is only one right index",
                "Indexes start at 0",
            ],
            difficulty="Medium",
            topics=["Arrays", "Searching"],
            shape="halving",
            variables={
                "a": "the input array, sorted, indexed from 0",
                "n": "the number of elements",
                "target": "the value to look for",
                "low": "the first index still being searched",
                "high": "the last index still being searched",
                "mid": "the middle index",
                "pos": "the variable that holds the answer, if the student uses one",
            },
            steps=[
                _step(
                    "low_start", "Low starts at", "Where does your low index start?",
                    "assign", 'the value low starts with, as "low = ..."',
                ),
                _step(
                    "high_start", "High starts at", "Where does your high index start?",
                    "assign", 'the value high starts with, as "high = ..."',
                ),
                _step(
                    "loop_end_condition", "Loop runs while",
                    "What exact condition keeps your loop running?",
                    "condition", "the condition for continuing the loop, about low and high",
                ),
                _step(
                    "middle", "Middle is", "How do you work out the middle index?",
                    "assign",
                    'how mid is worked out, as "mid = ...". Saying "the middle of low and high" '
                    "determines it",
                ),
                _step(
                    "comparison", "First check",
                    "What exact condition tells you that you have found the target?",
                    "condition", "the test for having found the target",
                ),
                _step(
                    "update", "If true, do", "What do you do when you have found it?",
                    "action",
                    'what is printed, returned or stored when it is found, as "print(...)" or '
                    '"pos = ..."',
                ),
                _step(
                    "direction", "Otherwise, check",
                    "If it is not found there, what exact condition do you check next?",
                    "condition",
                    "the test that decides which side to go on with, the first one the student "
                    "gives",
                ),
                _step(
                    "direction_true", "If that is true, do",
                    "When that condition is true, which variable changes, and to what exactly?",
                    "action",
                    "what is assigned when that test succeeds. \"Go to the right half\" does not "
                    "say what low or high becomes, so then it is missing",
                ),
                _step(
                    "direction_false", "If not, do",
                    "When that condition is false, which variable changes, and to what exactly?",
                    "action",
                    "what is assigned when that test fails. \"Go to the left half\" does not say "
                    "what low or high becomes, so then it is missing",
                ),
                _NOT_FOUND,
            ],
            inputs=[
                InputSpec(name="a", kind="array", length_name="n", increasing=True),
                InputSpec(name="target", kind="int"),
            ],
            example={"a": [2, 5, 8, 12, 16, 23], "target": 23},
            example_output="5",
            more_examples=[
                Example(input={"a": [1, 4, 9], "target": 5}, output="-1", note="5 is not there."),
            ],
        ),
        Problem(
            id="bubble-sort",
            title="Bubble Sort",
            statement="Given an array of n integers, sort it from smallest to largest with bubble "
            "sort, by swapping neighbours. Print the sorted elements separated by spaces.",
            constraints=[
                "1 to 10 elements",
                "Values can repeat, and all of them must be printed",
            ],
            difficulty="Medium",
            topics=["Arrays", "Sorting", "Nested loops"],
            shape="sort",
            variables={
                "a": "the input array, indexed from 0",
                "n": "the number of elements",
                "i": "the index of the outer loop",
                "j": "the index of the inner loop",
            },
            steps=[
                _step(
                    "outer_start", "Outer loop starts at", "Where does your outer loop start?",
                    "assign", 'the first value of the outer loop, as "i = ..."',
                ),
                _step(
                    "outer_condition", "Outer loop runs while",
                    "When exactly does your outer loop stop, or how many rounds does it make?",
                    "condition",
                    'the condition for continuing the outer loop, as "i < ..." or "i <= ..."',
                ),
                _step(
                    "inner_start", "Inner loop starts at", "Where does your inner loop start?",
                    "assign", 'the first value of the inner loop, as "j = ..."',
                ),
                _step(
                    "inner_condition", "Inner loop runs while",
                    "When exactly does your inner loop stop?",
                    "condition",
                    'the condition for continuing the inner loop, as "j < ..." or "j <= ..."',
                ),
                _step(
                    "comparison", "Each time, check",
                    "Which two elements do you compare, and what exact condition do you check?",
                    "condition", "the test made on two elements, with its operator",
                ),
                _step(
                    "update", "If true, do", "What do you do when that condition is true?",
                    "action",
                    'what happens when the test succeeds, as "swap(..., ...)", or as the '
                    "assignments the student gives, separated by commas",
                ),
                _step(
                    "early_stop", "Stop early", "Does your outer loop ever stop early?",
                    "choice",
                    '"stop" only if the student says that sorting ends when a round makes no '
                    "swap. Otherwise it is missing",
                    optional=True,
                ),
                _step(
                    "output", "At the end", "What does your program print at the end?",
                    "action", 'what is printed at the end; "print(a)" means the whole array',
                ),
            ],
            inputs=[InputSpec(name="a", kind="array", length_name="n", max_length=10)],
            example={"a": [5, 1, 4, 2]},
            example_output="1 2 4 5",
            more_examples=[
                Example(input={"a": [3, 1, 3]}, output="1 3 3", note="Both 3s are printed."),
            ],
        ),
    ]
}
