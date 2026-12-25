"""Prepares student code for parsing while keeping every line and column in place."""

import re

from .trace import CodeProblem

_TOKEN = re.compile(
    r"""//[^\n]*|/\*.*?\*/|/\*.*\Z|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.DOTALL
)
_INCLUDE = re.compile(r"\s*#\s*include\s*<\s*([\w./]+)\s*>\s*$")
_HEADERS = {"stdio.h", "stdlib.h", "limits.h", "math.h", "string.h"}


class CodeError(Exception):
    """The code cannot be run: it has syntax errors or uses unsupported C."""

    def __init__(self, problems: list[CodeProblem]):
        super().__init__(problems[0].message)
        self.problems = problems


def _spaces(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def clean(code: str) -> tuple[str, set[str]]:
    """Blank out comments and #include lines. Return the code and the headers used."""
    problems = []

    def comment(match: re.Match) -> str:
        text = match[0]
        if not text.startswith("/"):
            return text
        if text.startswith("/*") and (len(text) < 4 or not text.endswith("*/")):
            line = code.count("\n", 0, match.start()) + 1
            problems.append(
                CodeProblem(code="syntax_error", message="This comment is never closed.", line=line)
            )
        return _spaces(text)

    lines = _TOKEN.sub(comment, code.replace("\r\n", "\n").replace("\r", "\n")).split("\n")
    headers = set()
    for number, line in enumerate(lines, 1):
        if not line.lstrip().startswith("#"):
            continue
        lines[number - 1] = ""
        include = _INCLUDE.match(line)
        if include and include[1] in _HEADERS:
            headers.add(include[1])
        elif include:
            problems.append(
                CodeProblem(
                    code="unsupported",
                    message=f"The header <{include[1]}> is not supported.",
                    line=number,
                )
            )
        else:
            word = line.lstrip("# \t").split(maxsplit=1)
            problems.append(
                CodeProblem(
                    code="unsupported",
                    message=f"#{word[0] if word else ''} is not supported here.",
                    line=number,
                )
            )
    text = "\n".join(lines)
    problems += _unmatched_braces(text)
    if problems:
        raise CodeError(sorted(problems, key=lambda p: p.line or 0))
    return text, headers


def without_strings(text: str) -> str:
    return _TOKEN.sub(lambda match: _spaces(match[0]), text)


def _unmatched_braces(text: str) -> list[CodeProblem]:
    open_lines, line = [], 1
    for char in without_strings(text):
        if char == "\n":
            line += 1
        elif char == "{":
            open_lines.append(line)
        elif char == "}":
            if not open_lines:
                return [
                    CodeProblem(
                        code="syntax_error", message="This } has no matching {.", line=line
                    )
                ]
            open_lines.pop()
    return [
        CodeProblem(code="syntax_error", message="This { is never closed.", line=number)
        for number in open_lines[-1:]
    ]
