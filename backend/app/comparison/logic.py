"""Writes the steps of an algorithm as C, so the same interpreter can run them.

Nothing is corrected here: each expression is used as it is. Whatever the steps do not say,
but a program needs, is listed by `assumptions` and shown with the report.
"""

import re
from dataclasses import dataclass, field

from ..problems import Shape
from .registry import engine_of

_ASSIGNS = re.compile(r"[A-Za-z_]\w*\s*=(?!=)")
_OUTPUT = re.compile(r"(?:print|return)\b\s*(.+)")
_IN_BRACKETS = re.compile(r"\(([^()]*)\)")
_SWAP = re.compile(r"swap\s*\((.+)\)")

Steps = dict[str, str]


class LogicError(Exception):
    """The steps do not form logic that can run."""

    def __init__(self, step: str):
        super().__init__(step)
        self.step = step


@dataclass
class Writer:
    """Builds the program and remembers which line holds each step."""

    steps: Steps
    text: list[str] = field(default_factory=list)
    lines: dict[str, int] = field(default_factory=dict)

    def add(self, line: str, *names: str) -> None:
        self.text.append(line)
        for name in names:
            self.lines.setdefault(name, len(self.text))

    def start(self, name: str) -> str:
        """A step that must give a variable its first value."""
        if not _ASSIGNS.match(self.steps[name]) or len(_parts(self.steps[name])) > 1:
            raise LogicError(name)
        return self.steps[name]

    def value(self, name: str) -> str:
        """What is printed, returned or stored by a step."""
        text = self.steps[name]
        if output := _OUTPUT.fullmatch(text):
            return _IN_BRACKETS.sub(r"\1", output[1]) if _IN_BRACKETS.fullmatch(output[1]) else output[1]
        if _ASSIGNS.match(text) and len(_parts(text)) == 1:
            return text.split("=", 1)[1].strip()
        raise LogicError(name)

    def loop(self, start: str, condition: str, indent: str = "") -> None:
        variable = _loop_variable(self.start(start))
        update = "--" if _counts_down(self.steps, start, condition) else "++"
        self.add(
            f"{indent}for (int {self.steps[start]}; {self.steps[condition]}; {variable}{update}) {{",
            start, condition,
        )  # fmt: skip

    def actions(self, name: str, indent: str) -> None:
        """Assignments in the order they were given."""
        for part in _parts(self.steps[name]):
            if swap := _SWAP.fullmatch(part):
                pair = _parts(swap[1])
                if len(pair) != 2:
                    raise LogicError(name)
                self.add(f"{indent}int temp = {pair[0]};", name)
                self.add(f"{indent}{pair[0]} = {pair[1]};")
                self.add(f"{indent}{pair[1]} = temp;")
            elif re.match(r"(print|return|stop|continue|else|swap)\b", part):
                raise LogicError(name)
            else:
                self.add(f"{indent}{part};", name)


def _loop_variable(start: str) -> str:
    return start.split("=")[0].strip()


def _parts(text: str) -> list[str]:
    """Split at the commas that are not inside brackets."""
    parts, depth = [""], 0
    for char in text:
        depth += (char in "([") - (char in ")]")
        if char == "," and depth == 0:
            parts.append("")
        else:
            parts[-1] += char
    return [part.strip() for part in parts]


def _counts_down(steps: Steps, start: str, condition: str) -> bool:
    """True for conditions such as "i >= 0" or "0 <= i"."""
    name = re.escape(_loop_variable(steps[start]))
    return bool(re.search(rf"^{name}\s*>|<=?\s*{name}$", steps[condition].strip()))


def counts_down(steps: Steps) -> bool:
    return _counts_down(steps, "loop_start", "loop_end_condition")


def _uses_array(text: str) -> bool:
    return "[" in text


def assumptions(steps: Steps, shape: Shape = "scan") -> list[str]:
    """What had to be decided to run the logic, because the steps do not say it."""

    def direction(start: str, condition: str) -> str:
        change = "goes down" if _counts_down(steps, start, condition) else "goes up"
        return f"{_loop_variable(steps[start])} {change} by 1 after each round."

    pairs = [("loop_start", "loop_end_condition"), ("outer_start", "outer_condition"),
             ("inner_start", "inner_condition")]  # fmt: skip
    loops = [direction(*pair) for pair in pairs if set(pair) <= steps.keys()]
    return loops + engine_of(shape).assumptions(steps)


def two_best_assumptions(steps: Steps) -> list[str]:
    first = steps["second_start"].split("=", 1)[-1].strip()
    return [
        "The second check is made only when the first one is false.",
        "There is no second value if second is equal to max at the end."
        if _uses_array(first)
        else f"There is no second value if second is still {first} at the end.",
    ]


def halving_assumptions(steps: Steps) -> list[str]:
    return ["The search ends as soon as the target is found."]


def write_program(steps: Steps, shape: Shape = "scan") -> tuple[str, dict[str, int]]:
    """The program, and the line that holds each step."""
    clean = {name: text.strip().rstrip("; ") for name, text in steps.items()}
    for name, text in clean.items():
        if not text or any(char in text for char in ";{}\n"):
            raise LogicError(name)
    writer = Writer(clean)
    engine_of(shape).write(writer)
    return "\n".join(writer.text), writer.lines


def write_c(steps: Steps, shape: Shape = "scan") -> str:
    return write_program(steps, shape)[0]


def write_scan(w: Writer) -> None:
    """One loop that changes the answer. Without a check, it does so for every element."""
    start = w.start("initialisation")
    w.start("loop_start")
    if not _OUTPUT.fullmatch(w.steps["output"]):
        raise LogicError("output")
    w.add(f"int {start};", "initialisation")
    w.loop("loop_start", "loop_end_condition")
    if "comparison" in w.steps:
        w.add(f"    if ({w.steps['comparison']})", "comparison")
        w.add(f"        {w.steps['update']};", "update")
    else:
        w.add(f"    {w.steps['update']};", "update")
    w.add("}")
    w.add(f'printf("%d", {w.value("output")});', "output")


def write_find(w: Writer) -> None:
    stops = w.steps["after_match"]
    if stops not in ("stop", "continue"):
        raise LogicError("after_match")
    missing, found = w.steps["not_found"], w.value("update")
    # "else print -1" said about each element is not the same as printing -1 once at the end.
    each_time = missing.startswith("else")
    if each_time:
        w.steps["not_found"] = missing[4:].strip()
    absent = w.value("not_found")
    prints_each = bool(_OUTPUT.fullmatch(w.steps["update"])) and stops == "continue"
    w.add(f"int pos = {absent};", "not_found")
    w.loop("loop_start", "loop_end_condition")
    w.add(f"    if ({w.steps['comparison']}) {{", "comparison")
    w.add(f"        pos = {found};", "update")
    if prints_each or each_time:
        w.add('        printf("%d ", pos);')
    if stops == "stop":
        w.add("        break;", "after_match")
    if each_time:
        w.add("    } else {")
        w.add(f'        printf("%d ", {absent});')
        w.lines["not_found"] = len(w.text)
    w.add("    }")
    w.add("}")
    if each_time:
        return
    if prints_each:
        w.add(f"if (pos == {absent})")
        w.add('    printf("%d", pos);')
    else:
        w.add('printf("%d", pos);')


def write_two_best(w: Writer) -> None:
    second = w.start("second_start")
    first = second.split("=", 1)[1].strip()
    name = _loop_variable(second)
    largest = _loop_variable(w.start("initialisation"))
    w.add(f"int {w.steps['initialisation']};", "initialisation")
    w.add(f"int {second};", "second_start")
    w.loop("loop_start", "loop_end_condition")
    w.add(f"    if ({w.steps['comparison']}) {{", "comparison")
    w.actions("update", " " * 8)
    w.add(f"    }} else if ({w.steps['second_comparison']}) {{", "second_comparison")
    w.actions("second_update", " " * 8)
    w.add("    }")
    w.add("}")
    w.add(f"if ({name} == {largest if _uses_array(first) else first})")
    w.add(f'    printf("%d", {w.value("not_found")});', "not_found")
    w.add("else")
    w.add(f'    printf("%d", {w.value("output")});', "output")


def write_halving(w: Writer) -> None:
    middle = w.start("middle")
    w.add(f"int {w.start('low_start')};", "low_start")
    w.add(f"int {w.start('high_start')};", "high_start")
    w.add(f"int pos = {w.value('not_found')};", "not_found")
    w.add(f"while ({w.steps['loop_end_condition']}) {{", "loop_end_condition")
    w.add(f"    int {middle};", "middle")
    w.add(f"    if ({w.steps['comparison']}) {{", "comparison")
    w.add(f"        pos = {w.value('update')};", "update")
    w.add("        break;")
    w.add("    }")
    w.add(f"    if ({w.steps['direction']}) {{", "direction")
    w.actions("direction_true", " " * 8)
    w.add("    } else {")
    w.actions("direction_false", " " * 8)
    w.add("    }")
    w.add("}")
    w.add('printf("%d", pos);')


def write_sort(w: Writer) -> None:
    early = w.steps.get("early_stop")
    if early not in (None, "stop"):
        raise LogicError("early_stop")
    if not _OUTPUT.fullmatch(w.steps["output"]):
        raise LogicError("output")
    w.loop("outer_start", "outer_condition")
    if early:
        w.add("    int swaps = 0;")
    w.loop("inner_start", "inner_condition", "    ")
    w.add(f"        if ({w.steps['comparison']}) {{", "comparison")
    w.actions("update", " " * 12)
    if early:
        w.add("            swaps++;")
    w.add("        }")
    w.add("    }")
    if early:
        w.add("    if (swaps == 0)", "early_stop")
        w.add("        break;")
    w.add("}")
    printed = w.value("output")
    if printed == "a":
        w.add("for (int k = 0; k < n; k++)", "output")
        w.add('    printf("%d ", a[k]);')
    else:
        w.add(f'printf("%d", {printed});', "output")
