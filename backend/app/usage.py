"""Where usage is counted.

Supabase keeps the counts when the server restarts or runs more than once. The memory store
is only for a developer's own computer.
"""

import logging
from dataclasses import asdict, dataclass
from threading import Lock
from typing import Protocol

import httpx

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Claim:
    """A request to add `amount` to a counter that may not pass `cap`."""

    period: str
    name: str
    amount: int
    cap: int


class StoreUnavailable(Exception):
    """The counts could not be read, so nobody knows what is left."""


class Store(Protocol):
    def take(self, claims: list[Claim]) -> str | None:
        """Take every claim or none. Returns the name of the first limit reached."""


class MemoryStore:
    def __init__(self):
        self._used: dict[tuple[str, str], int] = {}
        self._lock = Lock()

    def take(self, claims: list[Claim]) -> str | None:
        with self._lock:
            for claim in claims:
                if self._used.get((claim.period, claim.name), 0) + claim.amount > claim.cap:
                    return claim.name
            for claim in claims:
                key = claim.period, claim.name
                self._used[key] = self._used.get(key, 0) + claim.amount
            return None


class SupabaseStore:
    def __init__(self, url: str, secret_key: str, transport: httpx.BaseTransport | None = None):
        self._http = httpx.Client(
            base_url=f"{url.rstrip('/')}/rest/v1/rpc/",
            headers={"apikey": secret_key},
            timeout=4,
            transport=transport,
        )

    def _call(self, function: str, arguments: dict):
        try:
            response = self._http.post(function, json=arguments)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            # The error text can contain the project address, so only its type is logged.
            status = getattr(getattr(error, "response", None), "status_code", None)
            logger.error("Usage store failed: %s %s", type(error).__name__, status)
            raise StoreUnavailable from error

    def take(self, claims: list[Claim]) -> str | None:
        refused = self._call("take_usage", {"claims": [asdict(claim) for claim in claims]})
        if refused is not None and refused not in {claim.name for claim in claims}:
            raise StoreUnavailable  # not an answer we know, so nothing is assumed
        return refused

    def tidy(self) -> int:
        return self._call("tidy_usage", {})
