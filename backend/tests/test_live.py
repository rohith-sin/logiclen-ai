"""Checks against the real Sarvam 105B API: pytest -m live"""

import pytest
from cases import CASES, differences

from app.config import get_settings
from app.main import get_extractor
from app.problems import PROBLEMS

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not get_settings().sarvam_api_key.get_secret_value(), reason="SARVAM_API_KEY not set"
    ),
]


@pytest.mark.parametrize("name", CASES)
def test_real_extraction(name):
    explanation, expected = CASES[name]
    result = get_extractor().extract(PROBLEMS["largest-element"], explanation)
    assert differences(result.intended_algorithm, expected) == []
