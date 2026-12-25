"""Runs student C code in a restricted interpreter and records every step.

Student code is parsed and interpreted here. It is never compiled or run natively,
and nothing in this package uses a language model.
"""

from .checker import Program
from .engine import Inputs, execute, prepare, run, run_quickly
from .source import CodeError
from .trace import CodeProblem, ExecutionResult

__all__ = [
    "CodeError",
    "CodeProblem",
    "ExecutionResult",
    "Inputs",
    "Program",
    "execute",
    "prepare",
    "run",
    "run_quickly",
]
