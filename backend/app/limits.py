"""Request limits that protect the Sarvam credits and the server.

Counts live in memory: they reset when the server restarts, and each server process has
its own. That suits one small instance. More instances would need a shared store.
"""

import ipaddress
import math
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Literal

from fastapi import Request

from .config import Settings, get_settings
from .errors import ServiceError

IST = timezone(timedelta(hours=5, minutes=30))
MAX_VISITORS = 10_000

Kind = Literal["sarvam", "feedback", "run"]
Product = Literal["chat", "speech", "decision", "translate", "voice"]


class Limits:
    def __init__(self, settings: Settings, clock=time.time):
        self._settings = settings
        self._clock = clock
        self._lock = Lock()
        self._recent: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._day = None
        self._spent: dict[str, int] = defaultdict(int)

    def _wait(self, key: tuple[str, str], limit: int, window: float, now: float) -> float:
        """Seconds until another request is allowed, or 0."""
        times = self._recent[key]
        while times and times[0] <= now - window:
            times.popleft()
        return times[0] + window - now if len(times) >= limit else 0

    def visit(self, visitor: str, kind: Kind) -> None:
        """Count one request from a visitor, or refuse it."""
        limit = {
            "sarvam": self._settings.visitor_sarvam_per_minute,
            "feedback": self._settings.visitor_feedback_per_minute,
            "run": self._settings.visitor_runs_per_minute,
        }[kind]
        with self._lock:
            now = self._clock()
            if len(self._recent) > MAX_VISITORS:
                self._recent = defaultdict(
                    deque, {k: v for k, v in self._recent.items() if v and v[-1] > now - 60}
                )
            wait = self._wait((visitor, kind), limit, 60, now)
            if wait:
                seconds = math.ceil(wait)
                raise ServiceError(
                    429,
                    f"That was a lot of requests in a short time. Try again in {seconds} s.",
                    "too_many_requests",
                    retry_after=seconds,
                )
            self._recent[visitor, kind].append(now)

    def spend(self, visitor: str, product: Product) -> None:
        """Count one paid Sarvam request against the daily limits, or refuse it."""
        with self._lock:
            now = datetime.fromtimestamp(self._clock(), IST)
            if self._day != now.date():
                self._day = now.date()
                self._spent.clear()
            total = {
                "chat": self._settings.daily_chat_requests,
                "speech": self._settings.daily_speech_requests,
                "decision": self._settings.daily_decision_requests,
                "translate": self._settings.daily_translate_requests,
                "voice": self._settings.daily_voice_requests,
            }[product]
            midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0)
            seconds = math.ceil((midnight - now).total_seconds())
            if self._spent[product] >= total:
                raise ServiceError(
                    503,
                    "LogicLens has used its Sarvam AI allowance for today. It resets at "
                    "midnight, India time.",
                    "daily_limit_reached",
                    retry_after=seconds,
                )
            if self._spent[visitor] >= self._settings.visitor_sarvam_per_day:
                raise ServiceError(
                    429,
                    "You have reached today's limit. It resets at midnight, India time.",
                    "visitor_limit_reached",
                    retry_after=seconds,
                )
            if product == "chat":
                time_now = now.timestamp()
                wait = self._wait(
                    ("everyone", "chat"), self._settings.chat_requests_per_minute, 60, time_now
                )
                if wait:
                    seconds = math.ceil(wait)
                    raise ServiceError(
                        503,
                        f"LogicLens is busy right now. Try again in {seconds} s.",
                        "busy",
                        retry_after=seconds,
                    )
                self._recent["everyone", "chat"].append(time_now)
            self._spent[product] += 1
            self._spent[visitor] += 1


def visitor_of(request: Request, trusted_proxies: int) -> str:
    """Identify a visitor by address.

    A visitor can write anything in X-Forwarded-For, so only the entries added by our own
    host's proxies are used, counted from the right.
    """
    address = request.client.host if request.client else "unknown"
    if trusted_proxies:
        # A header may be sent more than once; the proxies append to the last one.
        chain = ",".join(request.headers.getlist("x-forwarded-for")).split(",")
        if len(chain) >= trusted_proxies and chain[-trusted_proxies].strip():
            address = chain[-trusted_proxies].strip()
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return f"ip:{address[:64]}"
    if parsed.version == 6:  # one home or phone gets a whole /64
        return f"ip:{ipaddress.ip_network((parsed, 64), strict=False)}"
    return f"ip:{parsed}"


limits = Limits(get_settings())


def _visitor(request: Request) -> str:
    return visitor_of(request, get_settings().trusted_proxies)


def limit_sarvam(request: Request) -> str:
    """Dependency for routes that call Sarvam. Returns the visitor."""
    visitor = _visitor(request)
    limits.visit(visitor, "sarvam")
    return visitor


def limit_feedback(request: Request) -> str:
    """Dependency for routes that explain a finished comparison with Sarvam."""
    visitor = _visitor(request)
    limits.visit(visitor, "feedback")
    return visitor


def limit_runs(request: Request) -> None:
    """Dependency for routes that run code."""
    limits.visit(_visitor(request), "run")
