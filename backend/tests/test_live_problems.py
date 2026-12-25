"""Real Sarvam 105B on explanations of the newer problems. Costs about 0.02 rupees each."""

import pytest
from problem_explanations import EXPLANATIONS, wrong_steps

from app.config import get_settings
from app.main import get_extractor
from app.problems import PROBLEMS

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not get_settings().sarvam_api_key.get_secret_value(), reason="SARVAM_API_KEY not set"
    ),
]


@pytest.mark.parametrize("name", EXPLANATIONS)
def test_explanations_are_recorded_as_said(name):
    """A step may come back as a question, but never as something the student did not say."""
    problem_id, text, expected = EXPLANATIONS[name]
    logic = get_extractor().extract(PROBLEMS[problem_id], text).intended_algorithm
    asked = {question.step for question in logic.ambiguities}
    wrong = [w for w in wrong_steps(logic, expected) if w.split(":")[0] not in asked]
    assert not wrong
    assert len(asked - {step for step, want in expected.items() if want is None}) <= 2
