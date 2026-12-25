import logging
from collections.abc import Iterator
from contextlib import contextmanager

import httpx
from sarvamai.core.api_error import ApiError

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """A failure that is safe to show to API clients."""

    def __init__(
        self,
        status_code: int,
        message: str,
        code: str = "service_error",
        retry_after: int | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.code = code
        self.retry_after = retry_after


@contextmanager
def sarvam_errors(service: str) -> Iterator[None]:
    """Turn Sarvam and network failures into safe messages."""
    try:
        yield
    except ApiError as error:
        # The body can echo request details, so only the status is logged.
        logger.error("Sarvam API error: service=%s status=%s", service, error.status_code)
        if error.status_code in (401, 402, 403):
            raise ServiceError(
                503, f"The {service} service is not available.", "service_unavailable"
            ) from error
        if error.status_code == 429:
            raise ServiceError(
                429, "Too many requests. Try again shortly.", "rate_limited"
            ) from error
        raise ServiceError(
            502, f"The {service} service failed. Try again.", "service_failed"
        ) from error
    except httpx.TimeoutException as error:
        raise ServiceError(
            504, f"The {service} service took too long. Try again.", "service_timeout"
        ) from error
    except httpx.HTTPError as error:
        raise ServiceError(
            502, f"The {service} service could not be reached.", "service_unreachable"
        ) from error
