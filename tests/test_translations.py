"""Check that every translation has the same keys and placeholders as English."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

COMPONENT = Path(__file__).parent.parent / "custom_components" / "valhalla_travel_time"
TRANSLATIONS = COMPONENT / "translations"
LANGUAGES = ("en", "nl", "de", "fr")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _flatten(data: dict, prefix: str = "") -> dict[str, str]:
    """Flatten nested translation dicts to dotted keys."""
    flat: dict[str, str] = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, path))
        else:
            flat[path] = value
    return flat


def _load(path: Path) -> dict[str, str]:
    return _flatten(json.loads(path.read_text(encoding="utf-8")))


def test_strings_equals_english() -> None:
    """strings.json and translations/en.json must be identical."""
    assert _load(COMPONENT / "strings.json") == _load(TRANSLATIONS / "en.json")


def test_all_languages_present() -> None:
    """Exactly the supported languages are shipped."""
    assert sorted(p.stem for p in TRANSLATIONS.glob("*.json")) == sorted(LANGUAGES)


@pytest.mark.parametrize("language", [lang for lang in LANGUAGES if lang != "en"])
def test_same_keys_and_placeholders(language: str) -> None:
    """No missing or extra keys, same placeholders, no empty strings."""
    english = _load(TRANSLATIONS / "en.json")
    other = _load(TRANSLATIONS / f"{language}.json")
    assert sorted(set(english) - set(other)) == [], "missing keys"
    assert sorted(set(other) - set(english)) == [], "extra keys"
    for key, text in english.items():
        assert other[key].strip(), f"{key} is empty"
        assert sorted(PLACEHOLDER.findall(other[key])) == sorted(
            PLACEHOLDER.findall(text)
        ), f"{key}: placeholders differ"
