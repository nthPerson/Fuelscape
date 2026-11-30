"""Copy the two Spokane input files into the package, without personal fields.

Run from the project root. The raw downloads in data/spokane_2026/ hold street
addresses and parcel numbers; the copies written here keep only the fields the
package reads, so they can be shipped with it.
"""
import os

import geopandas as gpd

RAW = os.path.join("data", "spokane_2026")
OUT = os.path.join("fuelscape", "data", "spokane_2026")
os.makedirs(OUT, exist_ok=True)

# Building footprints: keep the object id and the damage status only
buildings = gpd.read_file(os.path.join(RAW, "structure_damage_spocoeoc.geojson"))
buildings = buildings[["OBJECTID", "DamageStatus", "geometry"]]
buildings.to_file(os.path.join(OUT, "buildings.geojson"), driver="GeoJSON", COORDINATE_PRECISION=7)

# Fire perimeters: keep the four fields read_fires uses
fires = gpd.read_file(os.path.join(RAW, "fire_perimeters_wfigs.geojson"))
fires = fires[["attr_IncidentName", "attr_FireDiscoveryDateTime", "attr_InitialLatitude", "attr_InitialLongitude", "geometry"]]
fires.to_file(os.path.join(OUT, "perimeters.geojson"), driver="GeoJSON", COORDINATE_PRECISION=7)
