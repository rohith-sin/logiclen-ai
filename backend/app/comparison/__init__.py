"""Compares expected, intended and implemented logic by running all three.

Everything here is deterministic. No language model takes part in a decision.
"""

from . import families as _families  # noqa: F401  registers every family
from . import known_results as _known  # noqa: F401  and the typical wrong results
from .engine import NotReady, compare, replay
from .report import ComparisonReport, Replay

__all__ = ["ComparisonReport", "NotReady", "Replay", "compare", "replay"]
