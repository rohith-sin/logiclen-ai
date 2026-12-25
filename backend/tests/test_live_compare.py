"""The whole path with the real Sarvam 105B: explanation, intent, comparison."""

import pytest
from fastapi.testclient import TestClient
from test_execution import SKIPS_LAST, largest

from app.config import get_settings
from app.main import app

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not get_settings().sarvam_api_key.get_secret_value(), reason="SARVAM_API_KEY not set"
    ),
]

RIGHT = (
    "Modati element ni max lo pettukuntanu. Tarvata index 1 nundi n-1 varaku velli, "
    "prathi element max kanna pedda ga unte max ni aa element tho update chestanu. "
    "Chivariki max print chestanu."
)
STARTS_AT_ZERO = (
    "max ni 0 tho start chesi, index 1 nundi i < n varaku loop chestanu. a[i] > max ayithe "
    "max = a[i] chestanu. Chivarlo max print chestanu."
)
UNCLEAR = "First element ni maximum ga consider chesi remaining elements anni compare chestha."


@pytest.mark.parametrize(
    ("explanation", "code", "verdict"),
    [
        (RIGHT, largest(), "correct"),
        (RIGHT, SKIPS_LAST, "implementation"),
        (STARTS_AT_ZERO, largest(start="0"), "conceptual"),
        (STARTS_AT_ZERO, SKIPS_LAST, "both"),
        (UNCLEAR, SKIPS_LAST, "unclear_explanation"),
    ],
)
def test_explanation_to_verdict(explanation, code, verdict):
    client = TestClient(app)
    intent = client.post("/api/v1/intent", json={"explanation": explanation}).json()
    # The student would confirm the intended logic here.
    report = client.post(
        "/api/v1/compare",
        json={
            "intended_algorithm": intent["intended_algorithm"],
            "confirmed": True,
            "code": code,
        },
    ).json()
    assert report["verdict"] == verdict, intent["intended_algorithm"]
