"""Compares expected, intended and implemented logic by running all three.

Everything here is deterministic. No language model takes part in a decision.
"""

from .engine import compare
from .report import ComparisonReport

__all__ = ["ComparisonReport", "compare"]
