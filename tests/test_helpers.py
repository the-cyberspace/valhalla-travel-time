"""Tests for coordinate parsing."""

from __future__ import annotations

import pytest

from custom_components.valhalla_travel_time.api import is_valid_url
from custom_components.valhalla_travel_time.helpers import parse_coordinates


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("52.0907,5.1214", (52.0907, 5.1214)),
        (" 52.0907, 5.1214 ", (52.0907, 5.1214)),
        ("52.0907 5.1214", (52.0907, 5.1214)),
        ("52.0907;5.1214", (52.0907, 5.1214)),
        ("north east", None),
        ("52.0907", None),
        ("1,2,3", None),
        ("91,5", None),
        ("52,181", None),
        ("", None),
    ],
)
def test_parse_coordinates(text: str, expected) -> None:
    """Only two numbers inside the valid range are accepted."""
    assert parse_coordinates(text) == expected


@pytest.mark.parametrize(
    ("url", "valid"),
    [
        ("http://valhalla.local:8002", True),
        ("https://valhalla.example.org/", True),
        ("http://192.0.2.10:8002", True),
        ("http://[2001:db8::1]:8002", True),
        (" http://valhalla.local:8002/ ", True),
        ("not a url", False),
        ("valhalla.local:8002", False),
        ("ftp://valhalla.local", False),
        ("http://", False),
        ("http://valhalla.local:0", False),
        ("http://valhalla.local:99999", False),
        ("http://valhalla.local:port", False),
        ("", False),
    ],
)
def test_is_valid_url(url: str, valid: bool) -> None:
    """Only http(s) URLs with a host and a sane port are accepted."""
    assert is_valid_url(url) is valid
