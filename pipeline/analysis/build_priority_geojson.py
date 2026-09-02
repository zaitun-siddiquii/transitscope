from pathlib import Path
import json

import pandas as pd
import geopandas as gpd
from shapely.geometry import shape
from shapely.ops import transform

# ============================================================
# FILES
# ============================================================

WARD_GEOMETRY_FILE = Path(
    "data/raw/wards/pune_pmc_wards_2026-05-26.geojson"
)

PRIORITY_FILE = Path(
    "data/processed/analysis/ward_priority_analysis.csv"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_priority_accessibility.geojson"
)


# ============================================================
# LOAD WARD GEOJSON
# ============================================================

print("Loading PMC ward geometries...")

with open(
    WARD_GEOMETRY_FILE,
    "r",
    encoding="utf-8",
) as f:
    geojson = json.load(f)


features = geojson["features"]

geometries = []
properties = []

for feature in features:

    geometry = shape(feature["geometry"])

    geometry = transform(
        lambda x, y, z=None: (y, x)
        if z is None
        else (y, x, z),
        geometry,
    )

    geometries.append(geometry)

    properties.append(
        feature["properties"]
    )


wards = gpd.GeoDataFrame(
    properties,
    geometry=geometries,
    crs="EPSG:4326",
)


print(
    f"Ward geometries loaded: {len(wards)}"
)


# ============================================================
# INSPECT WARD ID FIELD
# ============================================================

print("\nWard geometry columns:")

print(
    wards.columns.tolist()
)


# ============================================================
# NORMALIZE WARD IDS
# ============================================================

# The GIS file should contain wardnum.
# Convert to the same string representation
# used by the analysis dataset.

if "wardnum" not in wards.columns:

    raise ValueError(
        "Expected 'wardnum' in PMC ward geometry file."
    )


wards["ward_id"] = (
    wards["wardnum"]
    .astype(str)
    .str.strip()
)


priority = pd.read_csv(
    PRIORITY_FILE
)

priority["ward_id"] = (
    priority["ward_id"]
    .astype(str)
    .str.strip()
)


# ============================================================
# CHECK IDS
# ============================================================

print("\nChecking ward IDs...")

geometry_ids = set(
    wards["ward_id"]
)

priority_ids = set(
    priority["ward_id"]
)

missing_geometry = (
    priority_ids - geometry_ids
)

missing_priority = (
    geometry_ids - priority_ids
)

print(
    "Priority wards missing geometry:",
    len(missing_geometry)
)

print(
    "Geometry wards missing priority data:",
    len(missing_priority)
)

if missing_geometry:
    print(
        "Missing geometry IDs:",
        sorted(missing_geometry)
    )

if missing_priority:
    print(
        "Missing priority IDs:",
        sorted(missing_priority)
    )

if missing_geometry or missing_priority:

    raise ValueError(
        "Ward IDs do not match between geometry "
        "and priority data."
    )


# ============================================================
# MERGE
# ============================================================

print("\nJoining priority analysis to ward polygons...")

result = wards[
    [
        "ward_id",
        "geometry",
    ]
].merge(
    priority,
    on="ward_id",
    how="left",
    validate="one_to_one",
)


# ============================================================
# VALIDATE
# ============================================================

if len(result) != 58:

    raise ValueError(
        f"Expected 58 joined wards, found {len(result)}"
    )

if result["geometry"].isna().any():

    raise ValueError(
        "Some wards have missing geometry."
    )

if result["overall_priority"].isna().any():

    raise ValueError(
        "Some wards have missing priority data."
    )


# ============================================================
# SAVE
# ============================================================

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True,
)

# ------------------------------------------------------------
# Write GeoJSON directly with Python's json module.
#
# This avoids GeoPandas -> Pyogrio/Fiona because pyogrio's
# native DLL is blocked in the current Windows environment.
# ------------------------------------------------------------

features = []

for _, row in result.iterrows():

    properties = {}

    for column in result.columns:

        if column == "geometry":
            continue

        value = row[column]

        if pd.isna(value):
            value = None
        elif hasattr(value, "item"):
            value = value.item()

        properties[column] = value

    features.append(
        {
            "type": "Feature",
            "properties": properties,
            "geometry": row.geometry.__geo_interface__,
        }
    )


output_geojson = {
    "type": "FeatureCollection",
    "name": "ward_priority_accessibility",
    "crs": {
        "type": "name",
        "properties": {
            "name": "urn:ogc:def:crs:OGC:1.3:CRS84"
        },
    },
    "features": features,
}


with open(
    OUTPUT_FILE,
    "w",
    encoding="utf-8",
) as f:

    json.dump(
        output_geojson,
        f,
        ensure_ascii=False,
    )


print()
print("=== SPATIAL LAYER COMPLETE ===")
print(f"Wards: {len(result)}")
print(f"Saved: {OUTPUT_FILE}")