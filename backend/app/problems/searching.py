"""Problems about finding a value."""

from .model import Example, InputSpec, Problem
from .steps import AFTER_MATCH, FOUND, LOOP_END, LOOP_START, NOT_FOUND, step

PROBLEMS = [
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
        concept="Searching",
        difficulty="Easy",
        practises=["loop", "output"],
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
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Each time, check",
                "What exact condition do you check for each element?",
                "condition", "the test made on each element, with its operator",
            ),
            FOUND,
            AFTER_MATCH,
            NOT_FOUND,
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
        id="binary-search",
        title="Binary Search",
        statement="Given a sorted array of n different integers and a target, use binary "
        "search to print the index of the target. Print -1 if it is not in the array.",
        constraints=[
            "1 to 30 elements, sorted from smallest to largest",
            "No value appears twice, so there is only one right index",
            "Indexes start at 0",
        ],
        concept="Searching",
        difficulty="Medium",
        practises=["loop"],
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
            step(
                "low_start", "Low starts at", "Where does your low index start?",
                "assign", 'the value low starts with, as "low = ..."', about="low",
            ),
            step(
                "high_start", "High starts at", "Where does your high index start?",
                "assign", 'the value high starts with, as "high = ..."', about="high",
            ),
            step(
                "loop_end_condition", "Loop runs while",
                "What exact condition keeps your loop running?",
                "condition", "the condition for continuing the loop, about low and high",
            ),
            step(
                "middle", "Middle is", "How do you work out the middle index?",
                "assign",
                'how mid is worked out, as "mid = ...". Saying "the middle of low and high" '
                "determines it", about="mid",
            ),
            step(
                "comparison", "First check",
                "What exact condition tells you that you have found the target?",
                "condition", "the test for having found the target",
            ),
            step(
                "update", "If true, do", "What do you do when you have found it?",
                "action",
                'what is printed, returned or stored when it is found, as "print(...)" or '
                '"pos = ..."',
            ),
            step(
                "direction", "Otherwise, check",
                "If it is not found there, what exact condition do you check next?",
                "condition",
                "the test that decides which side to go on with, the first one the student "
                "gives",
            ),
            step(
                "direction_true", "If that is true, do",
                "When that condition is true, which variable changes, and to what exactly?",
                "action",
                "what is assigned when that test succeeds. \"Go to the right half\" does not "
                "say what low or high becomes, so then it is missing",
            ),
            step(
                "direction_false", "If not, do",
                "When that condition is false, which variable changes, and to what exactly?",
                "action",
                "what is assigned when that test fails. \"Go to the left half\" does not say "
                "what low or high becomes, so then it is missing",
            ),
            NOT_FOUND,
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
        id="last-occurrence",
        title="Last Occurrence",
        statement="Given an array of n integers and a target, print the index of the last "
        "element that equals the target. Print -1 if the target is not in the array.",
        constraints=[
            "1 to 30 elements, in any order",
            "Indexes start at 0",
            "If the target appears more than once, the answer is its last index",
        ],
        concept="Searching",
        difficulty="Easy",
        practises=["loop", "update"],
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
            LOOP_START,
            LOOP_END,
            step(
                "comparison", "Each time, check",
                "What exact condition do you check for each element?",
                "condition", "the test made on each element, with its operator",
            ),
            FOUND,
            AFTER_MATCH,
            NOT_FOUND,
        ],
        inputs=[
            InputSpec(name="a", kind="array", length_name="n"),
            InputSpec(name="target", kind="int"),
        ],
        example={"a": [7, 3, 9, 3], "target": 3},
        example_output="3",
        more_examples=[
            Example(input={"a": [4, 8, 6], "target": 5}, output="-1", note="5 is not there."),
        ],
        ideas=(
            "loop_end", "counts_from_one", "index_or_value", "first_or_last", "which_way",
            "one_miss", "assign_or_compare", "inside_or_after", "slip",
        ),
    ),
]
