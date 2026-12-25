import copy
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.intent import IntentExtractor
from app.limits import Limits
from app.main import app, get_extractor


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch):
    """Each test starts with its own unused request limits."""
    fresh = Limits(Settings(_env_file=None, local_mode=True, supabase_url=""))
    monkeypatch.setattr("app.limits.limits", fresh)
    monkeypatch.setattr("app.main.limits", fresh)
    return fresh


PARTIAL = "First element ni maximum ga consider chesi remaining elements anni compare chestha."


def step(evidence=None, expression=None, status=None):
    return {
        "evidence": evidence,
        "status": status or ("stated" if expression else "missing"),
        "expression": expression,
    }


@pytest.fixture
def partial_output():
    """A model answer for PARTIAL, shaped like the ones the real API returns."""
    return copy.deepcopy(
        {
            "traversal": {
                "evidence": "remaining elements anni",
                "elements": "all_except_first",
            },
            "condition_words": None,
            "loop_end_words": None,
            "initialisation": step("First element ni maximum ga consider chesi", "max = a[0]"),
            "loop_start": step(),
            "loop_end_condition": step(),
            "comparison": step(),
            "update": step(),
            "output": step(),
            "alternative_readings": [],
        }
    )


class FakeSarvam:
    """Stands in for SarvamAI; returns or raises each queued item in turn."""

    def __init__(self, *items):
        self.items = list(items)
        self.calls = []
        self.chat = self

    def completions_v2(self, **kwargs):
        self.calls.append(kwargs)
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        content = item if isinstance(item, str) else json.dumps(item)
        return SimpleNamespace(
            model="sarvam-105b",
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20),
            choices=[
                SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=content))
            ],
        )


@pytest.fixture
def api():
    """Returns a function that builds an HTTP client backed by a fake Sarvam."""

    def build(*items):
        fake = FakeSarvam(*items)
        app.dependency_overrides[get_extractor] = lambda: IntentExtractor(fake, "sarvam-105b")
        return TestClient(app), fake

    yield build
    app.dependency_overrides.clear()
