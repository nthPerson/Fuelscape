"""Cached download with retry.

A URL is downloaded once into a cache folder and reused after that.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import json
import os
import time

import requests

TRIES = 3
TIMEOUT_SECONDS = 60
WAIT_SECONDS = 5


def fetch(url, cache_dir):
    """Download url into cache_dir (a folder path) and return the local file path.

    If the file is already in the cache, no network call is made.
    """
    # The file name is the URL with "://" and "/" replaced by "_"
    file_name = url.replace("://", "_").replace("/", "_")
    path = os.path.join(cache_dir, file_name)
    if os.path.exists(path):
        return path

    # Try the download up to three times, waiting a little between tries.
    # After the last try the error is raised.
    for attempt in range(TRIES):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == TRIES - 1:
                raise
            time.sleep(WAIT_SECONDS)

    # Save the file in the cache folder
    os.makedirs(cache_dir, exist_ok=True)
    with open(path, "wb") as file:
        file.write(response.content)
    return path


def fetch_json(url, cache_dir):
    """Download url into cache_dir (see fetch) and return the parsed JSON."""
    path = fetch(url, cache_dir)
    with open(path, encoding="utf-8") as file:
        return json.load(file)
