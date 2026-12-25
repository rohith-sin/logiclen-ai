"""Writes the six steps of an algorithm as C, so the same interpreter can run them."""

import re

_ASSIGNS = re.compile(r"[A-Za-z_]\w*\s*=(?!=)")
_OUTPUT = re.compile(r"(?:print|return)\b\s*(.+)")
_IN_BRACKETS = re.compile(r"\(([^()]*)\)")


class LogicError(Exception):
    """The steps do not form logic that can run."""

    def __init__(self, step: str):
        super().__init__(step)
        self.step = step


def _loop_variable(start: str) -> str:
    return start.split("=")[0].strip()


def counts_down(steps: dict[str, str]) -> bool:
    """True for conditions such as "i >= 0" or "0 <= i"."""
    name = re.escape(_loop_variable(steps["loop_start"]))
    condition = steps["loop_end_condition"].strip()
    return bool(re.search(rf"^{name}\s*>|<=?\s*{name}$", condition))


def assumptions(steps: dict[str, str]) -> list[str]:
    """What had to be decided to run the logic, because the six steps do not say it."""
    name = _loop_variable(steps["loop_start"])
    change = "goes down" if counts_down(steps) else "goes up"
    return [f"{name} {change} by 1 after each round."]


def write_c(steps: dict[str, str]) -> str:
    """Nothing is corrected here: each expression is used as it is."""
    clean = {name: text.strip().rstrip("; ") for name, text in steps.items()}
    for name, text in clean.items():
        if not text or any(char in text for char in ";{}\n"):
            raise LogicError(name)
    for name in ("initialisation", "loop_start"):
        if not _ASSIGNS.match(clean[name]):
            raise LogicError(name)
    if not (output := _OUTPUT.fullmatch(clean["output"])):
        raise LogicError("output")
    printed = _IN_BRACKETS.sub(r"\1", output[1]) if _IN_BRACKETS.fullmatch(output[1]) else output[1]
    variable = _loop_variable(clean["loop_start"])
    update = "--" if counts_down(clean) else "++"
    return (
        f"int {clean['initialisation']};\n"
        f"for (int {clean['loop_start']}; {clean['loop_end_condition']}; {variable}{update}) {{\n"
        f"    if ({clean['comparison']})\n"
        f"        {clean['update']};\n"
        "}\n"
        f'printf("%d", {printed});'
    )


# The line of write_c's program that holds each step.
LINES = {
    "initialisation": 1,
    "loop_start": 2,
    "loop_end_condition": 2,
    "comparison": 3,
    "update": 4,
    "output": 6,
}
