"""Runs student C code in a restricted interpreter and records every step.

Student code is parsed and interpreted here. It is never compiled or run natively,
and nothing in this package uses a language model.
"""

from .engine import execute
from .trace import ExecutionResult

__all__ = ["ExecutionResult", "execute"]
