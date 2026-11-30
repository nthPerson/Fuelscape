"""Tests for fuelscape.utils.download. No network is used.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

from fuelscape.utils.download import fetch, fetch_json

# This host cannot exist, so a network call would fail
URL = "http://invalid.invalid/some/file.json"
FILE_NAME = "http_invalid.invalid_some_file.json"


def test_fetch_returns_cached_file(tmp_path):
    cache_dir = str(tmp_path)
    cached_path = os.path.join(cache_dir, FILE_NAME)
    with open(cached_path, "w") as file:
        file.write('{"a": 1}')

    assert fetch(URL, cache_dir) == cached_path


def test_fetch_json_returns_parsed_cached_file(tmp_path):
    cache_dir = str(tmp_path)
    with open(os.path.join(cache_dir, FILE_NAME), "w") as file:
        file.write('{"a": 1}')

    assert fetch_json(URL, cache_dir) == {"a": 1}
