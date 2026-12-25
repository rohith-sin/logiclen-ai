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
    },
    "linear-search": {
        "loop_start": "i = 0",
        "loop_end_condition": "i < n",
        "comparison": "a[i] == target",
        "update": "pos = i",
        "after_match": "stop",
        "not_found": "pos = -1",
    },
    "second-largest": {
        "initialisation": "max = a[0]",
        "second_start": "second = INT_MIN",
        "loop_start": "i = 1",
        "loop_end_condition": "i < n",
        "comparison": "a[i] > max",
        "update": "second = max, max = a[i]",
        "second_comparison": "a[i] > second && a[i] < max",
        "second_update": "second = a[i]",
        "output": "print(second)",
        "not_found": "print(-1)",
    },
    "binary-search": {
        "low_start": "low = 0",
        "high_start": "high = n - 1",
        "loop_end_condition": "low <= high",
        "middle": "mid = (low + high) / 2",
        "comparison": "a[mid] == target",
        "update": "pos = mid",
        "direction": "a[mid] < target",
        "direction_true": "low = mid + 1",
        "direction_false": "high = mid - 1",
        "not_found": "pos = -1",
    },
    "bubble-sort": {
        "outer_start": "i = 0",
        "outer_condition": "i < n - 1",
        "inner_start": "j = 0",
        "inner_condition": "j < n - i - 1",
        "comparison": "a[j] > a[j + 1]",
        "update": "swap(a[j], a[j + 1])",
        "output": "print(a)",
    },
}
