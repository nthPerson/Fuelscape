"""Fetch Sentinel-2 scene records from the Earth Search STAC service.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

from fuelscape.utils.download import fetch_json

STAC_URL = "https://earth-search.aws.element84.com/v1"
COLLECTION = "sentinel-2-l2a"


def get_item(item_id, cache_dir):
    """Fetch one scene by id.

    Takes a scene id and a cache folder path. Returns the scene dictionary.
    """
    url = STAC_URL + "/collections/" + COLLECTION + "/items/" + item_id
    return fetch_json(url, cache_dir)


def asset_href(item, name):
    """Return the web address of one asset of a scene.

    Takes a scene dictionary and an asset name such as "nir08".
    """
    return item["assets"][name]["href"]
