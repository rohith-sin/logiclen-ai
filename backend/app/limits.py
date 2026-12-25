"""Limits that protect the Sarvam credits and the server.

Money is counted in the store of `usage.py`, which survives restarts. If that store cannot
answer, or is missing on a hosted server, paid calls are refused. Running code stays possible.

A quick limit per minute is also kept in memory, so a burst from one visitor is stopped
before it reaches the store.
"""

import hashlib
import ipaddress
import logging
import math
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Literal

from fastapi import Request

from .config import Settings, get_settings
from .errors import ServiceError
from .usage import Claim, MemoryStore, Store, StoreUnavailable, SupabaseStore

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))
MAX_VISITORS = 10_000
UNITS = 10_000  # money is counted in ten-thousandths of a rupee, as whole numbers

Kind = Literal["sarvam", "feedback", "run"]
Product = Literal["chat", "speech", "decision", "translate", "voice"]


def store_for(settings: Settings) -> Store | None:
    key = settings.supabase_secret_key.get_secret_value()
    if settings.supabase_url and key:
        return SupabaseStore(settings.supabase_url, key)
    return MemoryStore() if settings.local_mode else None


class Limits:
    def __init__(self, settings: Settings, clock=time.time, store: Store | None = None):
        self._settings = settings
        self._clock = clock
        self._store = store or store_for(settings)
        self._lock = Lock()
        self._recent: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    @property
    def kept_in(self) -> str:
        if self._store is None:
            return "nowhere"
        return "memory" if isinstance(self._store, MemoryStore) else "database"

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
            times = self._recent[visitor, kind]
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= limit:
                seconds = math.ceil(times[0] + 60 - now) if times else 60
                raise ServiceError(
                    429,
                    f"That was a lot of requests in a short time. Try again in {seconds} s.",
                    "too_many_requests",
                    retry_after=seconds,
                )
            times.append(now)

    def _private(self, visitor: str, day: str) -> str:
        """A name for the store that cannot be turned back into an address."""
        key = self._settings.supabase_secret_key.get_secret_value().encode()[:64]
        return hashlib.blake2b(f"{day} {visitor}".encode(), key=key, digest_size=12).hexdigest()

    def _cost(self, product: Product, amount: float) -> int:
        """The price of one call, rounded up. `amount` is in seconds or characters."""
        settings = self._settings
        rupees = {
            "chat": settings.chat_call_rupees,
            "decision": settings.decision_call_rupees,
            "speech": amount * settings.speech_hour_rupees / 3600,
            "translate": amount * settings.translate_1000_rupees / 1000,
            "voice": amount * settings.voice_1000_rupees / 1000,
        }[product]
        return max(1, math.ceil(rupees * UNITS))

    def spend(self, visitor: str, product: Product, amount: float = 0) -> None:
        """Reserve the money for one Sarvam call before it is made, or refuse the call."""
        budget = self._settings.budget_rupees
        if self._store is None or budget is None:
            raise ServiceError(
                503, "The AI and voice features are not set up on this server.", "not_configured"
            )
        now = datetime.fromtimestamp(self._clock(), IST)
        day = now.date().isoformat()
        minute = now.isoformat(timespec="minutes")
        one = f"visitor {self._private(visitor, day)}"
        claims = [
            Claim(day, "budget", self._cost(product, amount), int(budget * UNITS)),
            Claim(day, one, 1, self._settings.visitor_sarvam_per_day),
            Claim(day, product, 1, getattr(self._settings, f"daily_{product}_requests")),
        ]
        if product == "chat":
            claims.append(Claim(minute, "minute", 1, self._settings.chat_requests_per_minute))
        try:
            refused = self._store.take(claims)
        except StoreUnavailable as error:
            raise ServiceError(
                503,
                "Today's Sarvam AI allowance cannot be checked, so AI and voice are off for "
                "now. Running and comparing code still works.",
                "limits_unavailable",
                retry_after=60,
            ) from error
        if refused in ("budget", product):
            raise ServiceError(
                503,
                "LogicLens has used its Sarvam AI allowance for today. It resets at "
                "midnight, India time.",
                "daily_limit_reached",
                retry_after=_until_midnight(now),
            )
        if refused == one:
            raise ServiceError(
                429,
                "You have reached today's limit. It resets at midnight, India time.",
                "visitor_limit_reached",
                retry_after=_until_midnight(now),
            )
        if refused:
            seconds = 60 - now.second
            raise ServiceError(
                503,
                f"LogicLens is busy right now. Try again in {seconds} s.",
                "busy",
                retry_after=seconds,
            )

    def run(self, visitor: str) -> None:
        """Count one run of student code. It costs processor time, not credits."""
        if self._store is None:
            return
        now = datetime.fromtimestamp(self._clock(), IST)
        day = now.date().isoformat()
        claims = [
            Claim(day, "runs", 1, self._settings.daily_runs),
            Claim(day, f"runs {self._private(visitor, day)}", 1, self._settings.visitor_runs_per_day),
        ]
        try:
            refused = self._store.take(claims)
        except StoreUnavailable:
            return  # the limit per minute still holds, and nothing is paid for
        if refused:
            everyone = refused == "runs"
            raise ServiceError(
                503 if everyone else 429,
                f"{'LogicLens has' if everyone else 'You have'} reached today's limit for running "
                "code. It resets at midnight, India time.",
                "daily_runs_reached",
                retry_after=_until_midnight(now),
            )

    def tidy(self) -> None:
        """Forget old counts. This also keeps a free database from being paused."""
        if isinstance(self._store, SupabaseStore):
            self._store.tidy()


def _until_midnight(now: datetime) -> int:
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return math.ceil((midnight - now).total_seconds())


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
    visitor = _visitor(request)
    limits.visit(visitor, "run")
    limits.run(visitor)


def refuse_other_sites(request: Request) -> None:
    """Dependency for every route: another website may not use this API through its visitors.

    Browsers set this header themselves. A script can leave it out, so the limits above are
    the real protection.
    """
    if request.headers.get("sec-fetch-site") not in ("cross-site", "same-site"):
        return
    # Opening a link to a page that only reads is harmless.
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    if request.headers.get("origin") not in get_settings().origins:
        raise ServiceError(403, "This API only serves its own website.", "other_site")
