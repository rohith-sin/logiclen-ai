"""Problems about building up a total or a count."""

from .model import Example, InputSpec, Problem
from .steps import COUNT_CHANGES, COUNT_STARTS, LOOP_END, LOOP_START, PRINTED, step

PROBLEMS = [
    Problem(
        id="sum-of-array",
        title="Sum of an Array",
        statement="Given an array of n integers, print the total of all its elements.",
        constraints=["1 to 30 elements, each from -1000 to 1000", "Every element counts once"],
        concept="Totals and counting",
        difficulty="Easy",
        practises=["start", "update"],
        topics=["Arrays", "Loops", "Totals"],
        shape="collect",
        variables={
            "a": "the input array, indexed from 0",
            "n": "the number of elements",
            "i": "the loop index",
            "sum": "the variable the student uses to hold the total so far",
        },
        steps=[
            step(
                "initialisation", "Before the loop",
                "What value does your total have before the loop starts?",
                "assign", 'the value the total starts with, as "sum = ..."', about="sum",
            ),
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Only if", "Do you use an element only in some cases?",
                "condition",
                "a test that decides whether an element is used, only if the student describes one. "
                "Otherwise it is missing",
                optional=True,
            ),
            step(
                "update", "Each time, do", "What exactly changes for each element?",
                "action", "what is assigned for each element",
            ),
            PRINTED,
        ],
        inputs=[InputSpec(name="a", kind="array", length_name="n", smallest=-1000, largest=1000)],
        example={"a": [4, 7, 1, 5]},
        example_output="17",
        more_examples=[
            Example(input={"a": [3, -8, 2]}, output="-3", note="Negative values count too."),
        ],
        ideas=(
            "loop_end", "counts_from_one", "wrong_start", "no_start", "replaces_total",
            "index_or_value", "count_or_sum", "extra_rule", "inside_or_after", "leaves_early",
            "slip",
        ),
    ),
    Problem(
        id="count-even",
        title="Count Even Numbers",
        statement="Given an array of n integers, print how many of them are even.",
        constraints=[
            "1 to 30 elements, each from -1000 to 1000",
            "0 is even, and negative numbers can be even too",
        ],
        concept="Totals and counting",
        difficulty="Easy",
        practises=["comparison", "update"],
        topics=["Arrays", "Loops", "Counting"],
        shape="collect",
        variables={
            "a": "the input array, indexed from 0",
            "n": "the number of elements",
            "i": "the loop index",
            "count": "the variable the student uses to hold the count so far",
        },
        steps=[
            COUNT_STARTS,
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Each time, check",
                "What exact condition tells you that an element is even?",
                "condition",
                "the test made on each element, with its operator. The word even alone does not say "
                "how it is tested, so then it is missing",
            ),
            COUNT_CHANGES,
            PRINTED,
        ],
        inputs=[InputSpec(name="a", kind="array", length_name="n", smallest=-1000, largest=1000)],
        example={"a": [7, 4, 9, 2, 6]},
        example_output="3",
        more_examples=[
            Example(input={"a": [-3, 0, -6]}, output="2", note="0 and -6 are even."),
        ],
        ideas=(
            "loop_end", "counts_from_one", "wrong_start", "no_start", "remainder", "count_or_sum",
            "no_condition", "assign_or_compare", "inside_or_after", "leaves_early", "slip",
        ),
    ),
    Problem(
        id="count-occurrences",
        title="Count Occurrences",
        statement="Given an array of n integers and a target, print how many times the target "
        "appears in the array.",
        constraints=["1 to 30 elements, in any order", "Print 0 if the target is not in the array"],
        concept="Totals and counting",
        difficulty="Easy",
        practises=["loop", "update"],
        topics=["Arrays", "Loops", "Counting"],
        shape="collect",
        variables={
            "a": "the input array, indexed from 0",
            "n": "the number of elements",
            "target": "the value to count",
            "i": "the loop index",
            "count": "the variable the student uses to hold the count so far",
        },
        steps=[
            COUNT_STARTS,
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Each time, check",
                "What exact condition do you check for each element?",
                "condition", "the test made on each element, with its operator",
            ),
            COUNT_CHANGES,
            PRINTED,
        ],
        inputs=[
            InputSpec(name="a", kind="array", length_name="n"),
            InputSpec(name="target", kind="int"),
        ],
        example={"a": [5, 2, 5, 8], "target": 5},
        example_output="2",
        more_examples=[
            Example(input={"a": [1, 4, 9], "target": 6}, output="0", note="6 is not there."),
        ],
        ideas=(
            "loop_end", "counts_from_one", "wrong_start", "no_start", "one_is_enough",
            "position_or_count", "count_or_sum", "no_condition", "assign_or_compare",
            "inside_or_after", "slip",
        ),
    ),
]
