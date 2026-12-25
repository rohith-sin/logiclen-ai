"""The original five problems must give the results they gave before the engine was generalised."""

import json

import pytest
from baseline import ORIGINAL, SAVED, cases, result, sent_to_sarvam

BASELINE = json.loads(SAVED.read_text(encoding="utf-8"))
CASES = {name: case for name, *case in cases()}


def test_no_saved_case_is_left_out():
    assert set(CASES) == set(BASELINE["cases"]) and len(CASES) == 115


@pytest.mark.parametrize("name", CASES)
def test_reports_and_playback_are_unchanged(name):
    assert result(*CASES[name]) == BASELINE["cases"][name]


@pytest.mark.parametrize("name", ORIGINAL)
def test_what_the_models_receive_is_unchanged(name):
    """The live tests were run on exactly these prompts, schemas and ideas."""
    assert sent_to_sarvam(name) == BASELINE["sent"][name]
