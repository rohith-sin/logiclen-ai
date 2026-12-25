"""Verified solutions, one expression per step of the intended logic.

Only the comparison may import this. The intent extraction prompt must never see it,
or the model could complete a student's logic with the right answer.
"""

REFERENCES: dict[str, dict[str, str]] = {
    "largest-element": {
        "initialisation": "max = a[0]",
        "loop_start": "i = 1",
        "loop_end_condition": "i < n",
        "comparison": "a[i] > max",
        "update": "max = a[i]",
        "output": "print(max)",
    }
}
