import json
from datetime import datetime

import httpx
import pytest
from starlette.requests import Request

from app.config import Settings
from app.errors import ServiceError
from app.limits import IST, Limits, visitor_of
from app.usage import MemoryStore, SupabaseStore


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 26, 12, 0, tzinfo=IST).timestamp()

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


def make(clock, store=None, **settings):
    settings = {"local_mode": True, "supabase_url": "", **settings}
    return Limits(Settings(_env_file=None, **settings), clock, store)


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


def test_daily_budget_protects_credits_from_many_visitors(clock):
    limits = make(clock, daily_budget_rupees=1, chat_call_rupees=0.3)
    for number in range(3):
        limits.spend(f"visitor {number}", "chat")
    error = refused(lambda: limits.spend("visitor 9", "chat"))
    assert (error.status_code, error.code) == (503, "daily_limit_reached")
    assert error.retry_after == 12 * 3600
    limits.spend("visitor 9", "voice", 50)  # exactly the last 0.10 rupees
    assert refused(lambda: limits.spend("visitor 9", "decision")).code == "daily_limit_reached"
    clock.now += 12 * 3600
    limits.spend("visitor 9", "chat")


@pytest.mark.parametrize(
    ("product", "amount", "rupees"),
    [("speech", 30, 0.25), ("speech", 1, 0.0084), ("voice", 200, 0.4), ("translate", 900, 1.8)],
)
def test_prices(clock, product, amount, rupees):
    assert make(clock)._cost(product, amount) == round(rupees * 10_000)


def test_a_restart_does_not_refill_the_budget(clock):
    store = MemoryStore()  # stands in for the database, which outlives the server
    make(clock, store, daily_budget_rupees=0.04).spend("one", "chat")
    after = make(clock, store, daily_budget_rupees=0.04)
    assert refused(lambda: after.spend("two", "chat")).code == "daily_limit_reached"


def test_one_feature_cannot_use_the_whole_budget(clock):
    limits = make(clock, daily_voice_requests=1)
    limits.spend("one", "voice", 10)
    assert refused(lambda: limits.spend("two", "voice", 10)).code == "daily_limit_reached"
    limits.spend("two", "chat")


def test_a_refused_call_takes_nothing(clock):
    limits = make(clock, daily_budget_rupees=0.04, visitor_sarvam_per_day=1)
    limits.spend("one", "decision")
    assert refused(lambda: limits.spend("one", "decision")).code == "visitor_limit_reached"
    limits.spend("two", "voice", 17)  # 0.034 is still there


@pytest.mark.parametrize("settings", [{}, {"daily_budget_rupees": 50}])
def test_a_hosted_server_without_a_store_never_pays(clock, settings):
    limits = make(clock, local_mode=False, supabase_secret_key="", **settings)
    assert limits.kept_in == "nowhere"
    assert refused(lambda: limits.spend("one", "chat")).code == "not_configured"
    limits.run("one")  # running code still works


def test_a_hosted_server_without_a_budget_never_pays(clock):
    limits = make(clock, MemoryStore(), local_mode=False)
    assert refused(lambda: limits.spend("one", "chat")).code == "not_configured"


def test_runs_have_a_daily_limit(clock):
    limits = make(clock, visitor_runs_per_day=1, daily_runs=2)
    limits.run("one")
    assert refused(lambda: limits.run("one")).status_code == 429
    limits.run("two")
    assert refused(lambda: limits.run("three")).status_code == 503


def supabase(clock, answer, **settings):
    seen = []

    def reply(request):
        seen.append(request)
        return answer(json.loads(request.content)) if callable(answer) else answer

    store = SupabaseStore("https://db.test/", "sb_secret_x", httpx.MockTransport(reply))
    return make(clock, store, supabase_secret_key="sb_secret_x", **settings), seen


def test_supabase_gets_every_claim_at_once_and_no_address(clock):
    limits, seen = supabase(clock, httpx.Response(200, text="null"), daily_budget_rupees=5)
    limits.spend("ip:1.2.3.4", "chat")
    (request,) = seen
    assert str(request.url) == "https://db.test/rest/v1/rpc/take_usage"
    assert request.headers["apikey"] == "sb_secret_x"
    claims = json.loads(request.content)["claims"]
    assert claims[0] == {"period": "2026-12-26", "name": "budget", "amount": 400, "cap": 50_000}
    assert (claims[3]["period"], claims[3]["name"]) == ("2026-12-26T12:00+05:30", "minute")
    assert "1.2.3.4" not in request.content.decode()


@pytest.mark.parametrize(("place", "code"), [(0, "daily_limit_reached"), (1, "visitor_limit_reached"), (2, "daily_limit_reached"), (3, "busy")])
def test_supabase_refusals(clock, place, code):
    limits, _ = supabase(clock, lambda body: httpx.Response(200, json=body["claims"][place]["name"]))
    assert refused(lambda: limits.spend("one", "chat")).code == code


@pytest.mark.parametrize(
    "answer", [httpx.Response(500), httpx.Response(401), httpx.Response(200, json="?"), httpx.Response(200, text="<p>")]
)
def test_no_answer_from_the_store_means_no_paid_call(clock, answer):
    limits, _ = supabase(clock, answer)
    error = refused(lambda: limits.spend("one", "chat"))
    assert (error.status_code, error.code) == (503, "limits_unavailable")
    limits.run("one")  # free, so it is allowed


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
    fresh_limits._settings.daily_budget_rupees = 0
    client, fake = api(partial_output)
    response = client.post("/api/v1/intent", json={"explanation": "first element is max"})
    assert (response.status_code, response.json()["code"]) == (503, "daily_limit_reached")
    assert fake.calls == []


def test_every_retry_counts_against_the_allowance(api, partial_output, fresh_limits):
    fresh_limits._settings.daily_budget_rupees = 0.08
    client, fake = api("not json", "not json", partial_output)
    response = client.post("/api/v1/intent", json={"explanation": "first element is max"})
    assert (response.status_code, response.json()["code"]) == (503, "daily_limit_reached")
    assert len(fake.calls) == 2


def test_another_website_cannot_use_the_api(api, partial_output, monkeypatch):
    client, fake = api(partial_output, partial_output)

    def ask(**headers):
        headers = {name.replace("_", "-"): value for name, value in headers.items()}
        return client.post("/api/v1/intent", json={"explanation": "first is max"}, headers=headers)

    elsewhere = {"sec_fetch_site": "cross-site", "origin": "https://other.example"}
    assert ask(**elsewhere).json()["code"] == "other_site"
    assert fake.calls == []
    assert ask(sec_fetch_site="same-origin").status_code == 200
    allowed = Settings(_env_file=None, allowed_origins="https://other.example/")
    monkeypatch.setattr("app.limits.get_settings", lambda: allowed)
    assert ask(**elsewhere).status_code == 200


def test_health_shows_what_is_set_up_but_no_values(api):
    body = api()[0].get("/api/v1/health").json()
    assert body["usage_kept_in"] == "memory"
    assert all(isinstance(value, bool) or value in ("ok", "memory") for value in body.values())


def test_daily_check_needs_the_secret(api, monkeypatch):
    client, _ = api()
    assert client.get("/api/v1/daily").status_code == 401
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(_env_file=None, cron_secret="abc"))
    assert client.get("/api/v1/daily", headers={"authorization": "Bearer ab"}).status_code == 401
    assert client.get("/api/v1/daily", headers={"authorization": "Bearer abc"}).status_code == 200
