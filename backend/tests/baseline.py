"""What the engine says about the original five problems, saved before it was generalised.

`python tests/baseline.py` writes `baseline.json`. Do that only when a change to these
results is intended, and look at the difference first.
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parents[1]), str(Path(__file__).parent)]

from problem_cases import CODE, RIGHT, WRONG_CODE, WRONG_THINKING, logic  # noqa: E402

from app import intent_steps  # noqa: E402
from app.comparison import compare, replay  # noqa: E402
from app.intent import build_messages  # noqa: E402
from app.misconceptions import ideas_for  # noqa: E402
from app.problems import PROBLEMS  # noqa: E402
from app.schemas import ModelOutput  # noqa: E402

SAVED = Path(__file__).with_name("baseline.json")
ORIGINAL = ("largest-element", "linear-search", "second-largest", "binary-search", "bubble-sort")

LARGEST = """int max = a[0];
for (int i = 1; i < n; i++) {
    if (a[i] > max)
        max = a[i];
}
printf("%d", max);"""
LARGEST_CODE = [
    LARGEST,
    *(
        LARGEST.replace(old, new)
        for old, new in [
            ("i < n;", "i < n - 1;"), ("i < n;", "i <= n;"), ("i = 1", "i = 2"), ("a[0]", "0"),
            ("a[i] > max", "a[i] < max"), ("a[i] > max", "a[i] >= max"), ("max = a[i];", "max = i;"),
            ("if (a[i] > max)", "if (max = a[i])"), ("    if (a[i] > max)\n", ""), ("i++", "i += 2"),
            ('printf("%d", max);', ""), ("max = a[i];", '{ max = a[i]; printf("%d ", max); }'),
            ("max = a[i];", "{ max = a[i]; break; }"), ("i++", ""), ("int max = a[0]", "int max"),
            ('"%d", max', '"%d", a[0]'), ("a[0]", "INT_MIN"), ("a[i] > max", "a[i] > a[i - 1]"),
        ]
    ),
]  # fmt: skip
LARGEST_THINKING = [
    {"initialisation": "max = 0"}, {"loop_start": "i = 2"}, {"loop_end_condition": "i < n - 1"},
    {"loop_end_condition": "i <= n"}, {"comparison": "a[i] < max"}, {"update": "max = i"},
    {"output": "print(a[0])"}, {"loop_start": "i = n - 1", "loop_end_condition": "i >= 1"},
]  # fmt: skip


def digest(value) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def cases():
    for number, code in enumerate(LARGEST_CODE):
        yield f"largest-element/code/{number}", "largest-element", {}, code
    for number, changes in enumerate(LARGEST_THINKING):
        yield f"largest-element/thinking/{number}", "largest-element", changes, LARGEST
    yield "largest-element/both", "largest-element", LARGEST_THINKING[0], LARGEST_CODE[1]
    for name in ORIGINAL[1:]:
        yield f"{name}/right", name, {}, CODE[name]
        for label, code in RIGHT[name].items():
            yield f"{name}/right/{label}", name, {}, code
        for number, (code, _) in enumerate(WRONG_CODE[name]):
            yield f"{name}/code/{number}", name, {}, code
        for number, (changes, _, _) in enumerate(WRONG_THINKING[name]):
            yield f"{name}/thinking/{number}", name, changes, CODE[name]
        yield f"{name}/both", name, WRONG_THINKING[name][0][0], WRONG_CODE[name][2][0]


def result(problem_id: str, changes: dict, code: str) -> dict:
    """The parts a student reads, and a fingerprint of everything else."""
    problem, thinking = PROBLEMS[problem_id], logic(problem_id, **changes)
    report = compare(problem, thinking, code)
    shown = report.findings[0].input if report.findings else problem.example
    player = replay(problem, thinking, code, shown)
    return {
        "verdict": report.verdict,
        "causes": [[f.kind, f.explanation.cause, f.explanation.example] for f in report.findings],
        "playback": [[s.kind, s.frame, s.cause] for s in player.splits],
        "report": digest(report.model_dump_json()),
        "replay": digest(player.model_dump_json()),
    }


def sent_to_sarvam(problem_id: str) -> dict:
    """Fingerprints of what the models get. The live tests were run on exactly this."""
    problem = PROBLEMS[problem_id]
    first = problem_id == "largest-element"
    contract = ModelOutput if first else intent_steps.output_model(problem_id)
    return {
        "prompt": digest(json.dumps(build_messages(problem, "my explanation"))),
        "schema": digest(json.dumps(contract.model_json_schema())),
        "ideas": digest(json.dumps(ideas_of(problem))),
    }


def ideas_of(problem) -> dict[str, str]:
    return {name: idea.criterion for name, idea in ideas_for(problem).items()}


def main() -> None:
    saved = {
        "sent": {name: sent_to_sarvam(name) for name in ORIGINAL},
        "cases": {name: result(*case) for name, *case in cases()},
    }
    SAVED.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(len(saved["cases"]), "cases saved")


if __name__ == "__main__":
    main()
