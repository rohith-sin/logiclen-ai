"""Shared knowledge about C expressions."""

import re

from pycparser import c_ast

INT_MIN, INT_MAX = -(2**31), 2**31 - 1
CONSTANTS = {"INT_MIN": INT_MIN, "INT_MAX": INT_MAX}

COMPARISONS = {"<", "<=", ">", ">=", "==", "!="}
ARITHMETIC = {"+", "-", "*", "/", "%"}
LOGICAL = {"&&", "||"}
ASSIGNMENTS = {"=", "+=", "-=", "*=", "/=", "%="}
STEP_OPERATORS = {"++", "--", "p++", "p--"}
UNARY = {"+", "-", "!"} | STEP_OPERATORS

_PRECEDENCE = {
    "||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, "<=": 4, ">": 4, ">=": 4,
    "+": 5, "-": 5, "*": 6, "/": 6, "%": 6,
}  # fmt: skip
_UNARY_LEVEL = 7

_INTEGER = re.compile(r"0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*")
_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'", "r": "\r"}
FORMAT = re.compile(r"%(?:(%)|(-?0?[1-9]?[0-9]?)[di])")
WHOLE_NUMBER = re.compile(r"\s*-?[0-9]{1,10}\s*")


def parse_int(text: str) -> int | None:
    """Return the value of a plain int constant, or None if it is not one."""
    if not _INTEGER.fullmatch(text):
        return None
    if text[:2] in ("0x", "0X"):
        value = int(text, 16)
    else:
        value = int(text, 8 if text.startswith("0") else 10)
    return value if value <= INT_MAX else None


def parse_string(literal: str) -> str | None:
    """Return the text of a string literal, or None if an escape is not supported."""
    body = literal[1:-1]
    if any(m[1] not in _ESCAPES for m in re.finditer(r"\\(.)", body)):
        return None
    return re.sub(r"\\(.)", lambda m: _ESCAPES[m[1]], body)


def text_of(node) -> str:
    """Write an expression back as C, with only the brackets it needs."""
    return _write(node, 0)


def _write(node, level: int) -> str:
    kind = type(node)
    if kind is c_ast.Constant:
        return node.value
    if kind is c_ast.ID:
        return node.name
    if kind is c_ast.ArrayRef:
        return f"{_write(node.name, _UNARY_LEVEL)}[{text_of(node.subscript)}]"
    if kind is c_ast.BinaryOp:
        own = _PRECEDENCE[node.op]
        text = f"{_write(node.left, own)} {node.op} {_write(node.right, own + 1)}"
        return f"({text})" if own < level else text
    if kind is c_ast.UnaryOp:
        inner = _write(node.expr, _UNARY_LEVEL)
        if node.op in ("p++", "p--"):
            return inner + node.op[1:]
        # A space keeps -(-x) from being shown as --x.
        return node.op + (" " if inner[0] == node.op[0] else "") + inner
    if kind is c_ast.Assignment:
        text = f"{text_of(node.lvalue)} {node.op} {text_of(node.rvalue)}"
        return f"({text})" if level else text
    if kind is c_ast.ExprList:
        text = ", ".join(_write(part, 1) if type(part) is c_ast.ExprList else text_of(part)
                         for part in node.exprs)
        return f"({text})" if level else text
    if kind is c_ast.InitList:
        return "{" + ", ".join(text_of(part) for part in node.exprs) + "}"
    if kind is c_ast.FuncCall:
        return f"{node.name.name}({text_of(node.args)})"
    raise TypeError(kind.__name__)
