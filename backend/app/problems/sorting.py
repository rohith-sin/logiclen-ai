"""Problems about ordering an array."""

from .model import Example, InputSpec, Problem
from .steps import step

PROBLEMS = [
    Problem(
        id="bubble-sort",
        title="Bubble Sort",
        statement="Given an array of n integers, sort it from smallest to largest with bubble "
        "sort, by swapping neighbours. Print the sorted elements separated by spaces.",
        constraints=[
            "1 to 10 elements",
            "Values can repeat, and all of them must be printed",
        ],
        concept="Sorting",
        difficulty="Medium",
        practises=["loop", "comparison", "update"],
        topics=["Arrays", "Sorting", "Nested loops"],
        shape="sort",
        variables={
            "a": "the input array, indexed from 0",
            "n": "the number of elements",
            "i": "the index of the outer loop",
            "j": "the index of the inner loop",
        },
        steps=[
            step(
                "outer_start", "Outer loop starts at", "Where does your outer loop start?",
                "assign", 'the first value of the outer loop, as "i = ..."', about="i",
            ),
            step(
                "outer_condition", "Outer loop runs while",
                "When exactly does your outer loop stop, or how many rounds does it make?",
                "condition",
                'the condition for continuing the outer loop, as "i < ..." or "i <= ..."',
            ),
            step(
                "inner_start", "Inner loop starts at", "Where does your inner loop start?",
                "assign", 'the first value of the inner loop, as "j = ..."', about="j",
            ),
            step(
                "inner_condition", "Inner loop runs while",
                "When exactly does your inner loop stop?",
                "condition",
                'the condition for continuing the inner loop, as "j < ..." or "j <= ..."',
            ),
            step(
                "comparison", "Each time, check",
                "Which two elements do you compare, and what exact condition do you check?",
                "condition", "the test made on two elements, with its operator",
            ),
            step(
                "update", "If true, do", "What do you do when that condition is true?",
                "action",
                'what happens when the test succeeds, as "swap(..., ...)", or as the '
                "assignments the student gives, separated by commas",
            ),
            step(
                "early_stop", "Stop early", "Does your outer loop ever stop early?",
                "choice",
                '"stop" only if the student says that sorting ends when a round makes no '
                "swap. Otherwise it is missing",
                optional=True,
            ),
            step(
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
