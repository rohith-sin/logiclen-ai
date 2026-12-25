"""Runs supabase/usage.sql on a real Postgres, with many requests at the same time.

Needs `psql` and TEST_DATABASE_URL, which must be an empty test database. GitHub Actions
provides both.
"""

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

URL = os.environ.get("TEST_DATABASE_URL")
SQL = Path(__file__).resolve().parents[2] / "supabase" / "usage.sql"
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")


def psql(sql, check=True):
    done = subprocess.run(
        [os.environ.get("PSQL", "psql"), "-XqAt", "-v", "ON_ERROR_STOP=1", "-d", URL],
        input=sql, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    if check:
        assert done.returncode == 0, done.stderr
        return done.stdout.strip()
    return done


@pytest.fixture(scope="module", autouse=True)
def database():
    # Supabase has these roles already.
    for role in ("anon", "authenticated", "service_role"):
        psql(f"do $$ begin create role {role}; exception when duplicate_object then null; end $$;")
    psql(SQL.read_text(encoding="utf-8"))
    psql("truncate private.usage")


def take(*claims, role="service_role"):
    fields = ("period", "name", "amount", "cap")
    text = json.dumps([dict(zip(fields, claim)) for claim in claims])
    return f"set role {role}; select coalesce(take_usage('{text}'), 'taken');"


def used(period):
    rows = psql(f"select name, used from private.usage where period = '{period}'").splitlines()
    return {name: int(count) for name, count in (row.split("|") for row in rows)}


def test_all_or_nothing():
    assert psql(take(("d1", "budget", 60, 100), ("d1", "one", 1, 1))) == "taken"
    assert psql(take(("d1", "budget", 10, 100), ("d1", "one", 1, 1))) == "one"
    assert psql(take(("d1", "budget", 50, 100), ("d1", "one", 1, 1))) == "budget"  # first in order
    assert used("d1") == {"budget": 60, "one": 1}
    assert psql(take(("d1", "budget", 40, 100))) == "taken"  # exactly the rest


def test_many_requests_at_once_never_pass_the_limit():
    """24 connections, each asking 25 times, with the claims in both orders."""

    def work(number):
        first, second = ("d2", "budget", 7, 1000), ("d2", f"visitor {number % 3}", 1, 1000)
        claims = (first, second) if number % 2 else (second, first)
        return psql(take(*claims) * 25).splitlines()

    with ThreadPoolExecutor(24) as pool:
        answers = [answer for lines in pool.map(work, range(24)) for answer in lines]
    assert len(answers) == 600
    assert answers.count("taken") == 142  # 142 * 7 = 994, and one more would pass 1000
    assert answers.count("budget") == 458
    counts = used("d2")
    assert counts.pop("budget") == 994
    assert sum(counts.values()) == 142


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_the_public_roles_can_do_nothing(role):
    for sql in (
        take(("d3", "budget", 1, 1), role=role),
        f"set role {role}; select tidy_usage();",
        f"set role {role}; select * from private.usage;",
    ):
        done = psql(sql, check=False)
        assert done.returncode != 0 and "permission denied" in done.stderr


def test_old_counts_are_deleted_and_the_file_can_run_again():
    psql(take(("new", "budget", 5, 10)))
    psql("insert into private.usage values ('old', 'budget', 1, now() - interval '4 days')")
    assert psql("set role service_role; select tidy_usage();") == "1"
    psql(SQL.read_text(encoding="utf-8"))
    assert used("new") == {"budget": 5} and used("old") == {}
