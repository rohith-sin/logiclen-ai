"""Problems about keeping the best element so far."""

from .model import Example, InputSpec, Problem
from .steps import LOOP_END, LOOP_START, PRINTED, step

PROBLEMS = [
    Problem(
        id="largest-element",
        title="Largest Element in an Array",
        statement="Given an array of n integers (n >= 1), print its largest element.",
        constraints=["1 to 30 elements", "Values can be negative"],
        concept="Largest and smallest",
        difficulty="Easy",
        practises=["start"],
        topics=["Arrays", "Loops"],
        shape="scan",
        reader="first",
        variables={
            "a": "the input array, indexed from 0",
            "n": "the number of elements",
            "i": "the loop index",
            "max": "the variable the student uses to hold the answer so far",
        },
        # The extraction prompt for this problem is written out in intent.py.
        steps=[
            step(
                "initialisation", "Before the loop",
                "What value does your answer variable have before the loop starts?",
                "assign", "the value the answer variable starts with", about="max",
            ),
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Each time, check",
                "What exact condition do you check for each element?",
                "condition", "the test made on each element, with its operator",
            ),
            step(
                "update", "If true, do", "What do you change when that condition is true?",
                "action", "what is assigned when the test succeeds",
            ),
            step(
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
        id="smallest-element",
        title="Smallest Element in an Array",
        statement="Given an array of n integers (n >= 1), print its smallest element.",
        constraints=["1 to 30 elements", "Values can be negative"],
        concept="Largest and smallest",
        difficulty="Easy",
        practises=["start", "comparison"],
        topics=["Arrays", "Loops"],
        shape="scan",
        variables={
            "a": "the input array, indexed from 0",
            "n": "the number of elements",
            "i": "the loop index",
            "min": "the variable the student uses to hold the answer so far",
        },
        steps=[
            step(
                "initialisation", "Before the loop",
                "What value does your answer variable have before the loop starts?",
                "assign", 'the value the answer variable starts with, as "min = ..."', about="min",
            ),
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Each time, check",
                "What exact condition do you check for each element?",
                "condition", "the test made on each element, with its operator",
            ),
            step(
                "update", "If true, do", "What do you change when that condition is true?",
                "action", "what is assigned when the test succeeds",
            ),
            PRINTED,
        ],
        inputs=[InputSpec(name="a", kind="array", length_name="n")],
        example={"a": [6, 4, 8, 3]},
        example_output="3",
        more_examples=[
            Example(input={"a": [-2, 0, -5]}, output="-5", note="Some values are negative."),
        ],
        ideas=(
            "loop_end", "counts_from_one", "small_start", "small_direction", "index_or_value",
            "small_no_check", "assign_or_compare", "inside_or_after", "leaves_early", "no_start",
            "slip",
        ),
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
        concept="Largest and smallest",
        difficulty="Medium",
        practises=["start", "comparison", "update"],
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
            step(
                "initialisation", "Largest starts as",
                "What value does your variable for the largest have before the loop?",
                "assign", 'the value the largest starts with, as "max = ..."', about="max",
            ),
            step(
                "second_start", "Second starts as",
                "What value does your variable for the second largest have before the loop?",
                "assign", 'the value the second largest starts with, as "second = ..."', about="second",
            ),
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "First check",
                "What exact condition do you check first for each element?",
                "condition", "the first test made on each element, about the largest",
            ),
            step(
                "update", "If true, do",
                "What do you change when that first condition is true, and in what order?",
                "action",
                "everything that is assigned when the first test succeeds, in the order the "
                'student gives, separated by commas, such as "x = ..., y = ..."',
            ),
            step(
                "second_comparison", "Otherwise, check",
                "If the first condition is false, what exact condition do you check next?",
                "condition",
                "the other test, about the second largest, with every part the student gives, "
                "joined with && or ||. Leave out any part that is not said",
            ),
            step(
                "second_update", "If that is true, do",
                "What do you change when the second condition is true?",
                "action", "what is assigned when the second test succeeds",
            ),
            step(
                "output", "At the end",
                "What does your program print at the end?",
                "action", 'what is printed at the end when there is an answer, as "print(...)"',
            ),
            step(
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
]
