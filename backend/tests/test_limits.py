from datetime import datetime

import pytest
from starlette.requests import Request

from app.config import Settings
from app.errors import ServiceError
from app.limits import IST, Limits, visitor_of


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 26, 12, 0, tzinfo=IST).timestamp()

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


def make(clock, **settings):
    return Limits(Settings(_env_file=None, **settings), clock)


def refused(action) -> ServiceError:
    with pytest.raises(ServiceError) as caught:
        action()
    return caught.value


def test_visitor_is_slowed_down_and_then_allowed_again(clock):
    limits = make(clock, visitor_sarvam_per_minute=2)
    limits.visit("one", "sarvam")
    clock.now += 20
    limits.visit("one", "sarvam")
    error = refused(lambda: limits.visit("one", "sarvam"))
    assert (error.status_code, error.code, error.retry_after) == (429, "too_many_requests", 40)
    limits.visit("two", "sarvam")  # others are not affected
    limits.visit("one", "run")  # nor is running code
    clock.now += 40
    limits.visit("one", "sarvam")


def test_daily_total_protects_credits_from_many_visitors(clock):
    limits = make(clock, daily_chat_requests=3)
    for number in range(3):
        limits.spend(f"visitor {number}", "chat")
    error = refused(lambda: limits.spend("visitor 9", "chat"))
    assert (error.status_code, error.code) == (503, "daily_limit_reached")
    assert error.retry_after == 12 * 3600
    limits.spend("visitor 9", "speech")  # counted on its own
    clock.now += 12 * 3600
    limits.spend("visitor 9", "chat")


def test_one_visitor_cannot_use_the_whole_day(clock):
    limits = make(clock, visitor_sarvam_per_day=2)
    limits.spend("one", "chat")
    limits.spend("one", "speech")
    assert refused(lambda: limits.spend("one", "chat")).code == "visitor_limit_reached"
    limits.spend("two", "chat")


def test_all_visitors_together_stay_under_the_sarvam_rate(clock):
    limits = make(clock, chat_requests_per_minute=2)
    limits.spend("one", "chat")
    limits.spend("two", "chat")
    error = refused(lambda: limits.spend("three", "chat"))
    assert (error.status_code, error.code, error.retry_after) == (503, "busy", 60)
    clock.now += 60
    limits.spend("three", "chat")


def request(forwarded=(), host="10.0.0.1"):
    headers = [(b"x-forwarded-for", value.encode()) for value in forwarded]
    return Request({"type": "http", "headers": headers, "client": (host, 1)})


@pytest.mark.parametrize(
    ("proxies", "forwarded", "expected"),
    [
        (0, ["1.1.1.1"], "ip:10.0.0.1"),  # not trusted, so ignored
        (1, ["1.1.1.1"], "ip:1.1.1.1"),
        (1, ["9.9.9.9, 1.1.1.1"], "ip:1.1.1.1"),  # 9.9.9.9 was invented by the visitor
        (1, ["9.9.9.9", "1.1.1.1"], "ip:1.1.1.1"),
        (2, ["1.1.1.1, 172.16.0.1"], "ip:1.1.1.1"),
        (2, ["1.1.1.1"], "ip:10.0.0.1"),
        (1, [], "ip:10.0.0.1"),
        (1, ["2001:db8:1:2:3:4:5:6"], "ip:2001:db8:1:2::/64"),
    ],
)
def test_visitor_address_cannot_be_faked(proxies, forwarded, expected):
    assert visitor_of(request(forwarded), proxies) == expected


def test_limited_requests_never_reach_sarvam(api, partial_output, fresh_limits):
    fresh_limits._settings.visitor_sarvam_per_minute = 2
    client, fake = api(partial_output, partial_output, partial_output)
    codes = [
        client.post("/api/v1/intent", json={"explanation": "first element is max"})
        for _ in range(3)
    ]
    assert [r.status_code for r in codes] == [200, 200, 429]
    assert int(codes[2].headers["retry-after"]) > 0
    assert len(fake.calls) == 2


def test_empty_allowance_stops_paid_calls(api, partial_output, fresh_limits):
    fresh_limits._settings.daily_chat_requests = 0
    client, fake = api(partial_output)
    response = client.post("/api/v1/intent", json={"explanation": "first element is max"})
    assert (response.status_code, response.json()["code"]) == (503, "daily_limit_reached")
    assert fake.calls == []


def test_every_retry_counts_against_the_allowance(api, partial_output, fresh_limits):
    fresh_limits._settings.daily_chat_requests = 2
    client, fake = api("not json", "not json", partial_output)
    response = client.post("/api/v1/intent", json={"explanation": "first element is max"})
    assert (response.status_code, response.json()["code"]) == (503, "daily_limit_reached")
    assert len(fake.calls) == 2
