"""Tests for coordinate parsing."""

from __future__ import annotations

import pytest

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
