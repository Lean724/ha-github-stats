"""Validate strings.json and all 10 mandatory translation files."""

from __future__ import annotations

import json
from pathlib import Path

REQUIRED_LANGUAGES = ["en", "es", "zh-Hans", "de", "it", "fr", "pt", "ru", "pl", "nl"]
BASE_DIR = Path(__file__).parent.parent / "custom_components" / "github_stats"


def _collect_keys(obj: dict, prefix: str = "") -> list[str]:
    keys: list[str] = []
    for k, v in obj.items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            keys.extend(_collect_keys(v, path))
        else:
            keys.append(path)
    return sorted(keys)


def _lookup(obj: dict, path: str):
    curr = obj
    for part in path.split("."):
        curr = curr[part]
    return curr


def test_all_10_translations_match_strings_json():
    strings_data = json.loads((BASE_DIR / "strings.json").read_text(encoding="utf-8"))
    base_keys = _collect_keys(strings_data)

    translations_dir = BASE_DIR / "translations"
    for lang in REQUIRED_LANGUAGES:
        lang_file = translations_dir / f"{lang}.json"
        assert lang_file.is_file(), f"Missing translation file: {lang_file.name}"
        lang_data = json.loads(lang_file.read_text(encoding="utf-8"))
        assert _collect_keys(lang_data) == base_keys, f"Key mismatch in {lang}.json"
        for key in base_keys:
            val = _lookup(lang_data, key)
            assert isinstance(val, str) and val.strip(), f"Empty translation: {lang}.{key}"
