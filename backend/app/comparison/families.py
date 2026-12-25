"""Registers how each family is run, tested and explained. The families are in ../families.py."""

from . import inputs, logic
from .causes import (
    CollectExplainer,
    FindExplainer,
    HalvingExplainer,
    SortExplainer,
    TwoBestExplainer,
)
from .divergence import different_array, different_range
from .explain import Explainer
from .registry import ENGINES, Engine

ENGINES |= {
    "scan": Engine(logic.write_scan, Explainer, inputs.any_arrays),
    "collect": Engine(logic.write_scan, CollectExplainer, inputs.any_arrays),
    "find": Engine(logic.write_find, FindExplainer, inputs.arrays_with_targets),
    "two_best": Engine(
        logic.write_two_best, TwoBestExplainer, inputs.any_arrays, logic.two_best_assumptions
    ),
    "halving": Engine(
        logic.write_halving, HalvingExplainer, inputs.sorted_with_targets,
        logic.halving_assumptions, different_range,
    ),
    "sort": Engine(
        logic.write_sort, SortExplainer, inputs.arrays_to_sort, first_difference=different_array
    ),
}  # fmt: skip
