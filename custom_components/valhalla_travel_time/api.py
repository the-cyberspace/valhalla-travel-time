"""Small client for the route and status endpoints of a Valhalla server."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .const import REQUEST_TIMEOUT

# Valhalla error codes that mean "the server works, but there is no route".
NO_ROUTE_ERROR_CODES = {170, 171, 442, 443}


class ValhallaError(Exception):
    """Base error for the Valhalla client."""


class ValhallaConnectionError(ValhallaError):
    """The server could not be reached or answered with something unexpected."""


class ValhallaNoRouteError(ValhallaError):
    """The server answered, but found no route between the locations."""


@dataclass(frozen=True, slots=True)
class Route:
    """Summary of one route."""

    duration_minutes: float
    distance_km: float


def normalize_url(url: str) -> str:
    """Strip whitespace and trailing slashes from a server URL."""
    return url.strip().rstrip("/")


def is_valid_url(url: str) -> bool:
    """Return True for an http(s) URL with a host, such as http://valhalla.local:8002."""
    try:
        parts = urlsplit(normalize_url(url))
        port = parts.port  # raises ValueError for a port that is not a number
    except ValueError:
        return False
    return (
        parts.scheme in ("http", "https")
        and bool(parts.hostname)
        and " " not in parts.netloc
        and (port is None or 0 < port < 65536)
    )


class ValhallaClient:
    """Talk to one Valhalla server."""

    def __init__(
        self, session: aiohttp.ClientSession, url: str, user_agent: str
    ) -> None:
        """Store the session, base URL and User-Agent header."""
        self._session = session
        self._url = normalize_url(url)
        self._user_agent = user_agent

    async def _request(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.request(
                    method,
                    f"{self._url}{path}",
                    json=payload,
                    headers={"User-Agent": self._user_agent},
                ) as resp:
                    status = resp.status
                    data = await resp.json(content_type=None)
        except (TimeoutError, aiohttp.ClientError, ValueError) as err:
            raise ValhallaConnectionError(str(err) or type(err).__name__) from err
        if not isinstance(data, dict):
            raise ValhallaConnectionError("unexpected response")
        if status >= 400:
            if data.get("error_code") in NO_ROUTE_ERROR_CODES:
                raise ValhallaNoRouteError(str(data.get("error", "no route")))
            raise ValhallaConnectionError(
                f"HTTP {status}: {data.get('error', 'error')}"
            )
        return data

    async def status(self) -> str:
        """Return the server version; raises when this is not a Valhalla server."""
        data = await self._request("GET", "/status")
        version = data.get("version")
        if not isinstance(version, str):
            raise ValhallaConnectionError("no Valhalla version in /status")
        return version

    async def route(
        self,
        origin: tuple[float, float],
        destination: tuple[float, float],
        costing: str,
    ) -> Route:
        """Calculate one route and return its duration and length."""
        payload = {
            "locations": [
                {"lat": origin[0], "lon": origin[1]},
                {"lat": destination[0], "lon": destination[1]},
            ],
            "costing": costing,
            "units": "kilometers",
            "directions_type": "none",
        }
        data = await self._request("POST", "/route", payload)
        try:
            summary = data["trip"]["summary"]
            return Route(
                duration_minutes=float(summary["time"]) / 60,
                distance_km=float(summary["length"]),
            )
        except (KeyError, TypeError, ValueError) as err:
            raise ValhallaConnectionError("no route summary in response") from err
