import re
from pathlib import Path

import geopandas as gpd
import pandas as pd


OSM_FILE = Path("data/processed/osm/pune_5km.osm.pbf")
OUT = Path("data/processed/destinations")
OUT.mkdir(parents=True, exist_ok=True)

HEALTHCARE = {
    "hospital": "hospital",
    "clinic": "clinic",
    "doctors": "doctor",
    "dentist": "dentist",
    "pharmacy": "pharmacy",
}

EDUCATION = {
    "school": "school",
    "kindergarten": "kindergarten",
    "college": "college",
    "university": "university",
}


def clean(value):
    if value is None or pd.isna(value):
        return None
    value = str(value).strip().lower()
    return value if value else None


def parse_other_tags(value):
    if value is None or pd.isna(value):
        return {}

    text = str(value)

    pairs = re.findall(r'"([^"]+)"=>"([^"]*)"', text)

    return {
        key.lower(): val.lower().strip()
        for key, val in pairs
    }


def get_tags(row):
    tags = {}

    for key in ["amenity", "healthcare", "education"]:
        value = clean(row.get(key))
        if value:
            tags[key] = value

    other = parse_other_tags(row.get("other_tags"))

    for key in ["amenity", "healthcare", "education"]:
        if key not in tags and key in other:
            tags[key] = other[key]

    return tags


def classify(row):
    tags = get_tags(row)

    healthcare = tags.get("healthcare")
    education = tags.get("education")
    amenity = tags.get("amenity")

    if healthcare:
        for value in healthcare.split(";"):
            value = value.strip()

            if value in HEALTHCARE:
                return "healthcare", HEALTHCARE[value]

    if education:
        for value in education.split(";"):
            value = value.strip()

            if value in EDUCATION:
                return "education", value

    if amenity:
        for value in amenity.split(";"):
            value = value.strip()

            if value in HEALTHCARE:
                return "healthcare", HEALTHCARE[value]

            if value in EDUCATION:
                return "education", EDUCATION[value]

    return None, None


def process_layer(layer_name):
    print(f"Reading {layer_name}...")

    gdf = gpd.read_file(
        OSM_FILE,
        layer=layer_name,
    )

    print(f"  source features: {len(gdf)}")
    print(f"  columns: {list(gdf.columns)}")

    rows = []

    for _, row in gdf.iterrows():
        category, subcategory = classify(row)

        if category is None:
            continue

        geometry = row.geometry

        if geometry is None or geometry.is_empty:
            continue

        if layer_name == "multipolygons":
            geometry = geometry.representative_point()

        rows.append(
            {
                "osm_id": str(row.get("osm_id", "")),
                "name": row.get("name"),
                "category": category,
                "subcategory": subcategory,
                "source_layer": layer_name,
                "geometry": geometry,
            }
        )

    result = gpd.GeoDataFrame(
        rows,
        geometry="geometry",
        crs="EPSG:4326",
    )

    print(f"  candidates: {len(result)}")

    return result


def main():
    points = process_layer("points")
    areas = process_layer("multipolygons")

    candidates = pd.concat(
        [points, areas],
        ignore_index=True,
    )

    candidates = gpd.GeoDataFrame(
        candidates,
        geometry="geometry",
        crs="EPSG:4326",
    )

    candidates["name"] = (
        candidates["name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    output = OUT / "osm_destination_candidates.gpkg"

    candidates.to_file(
        output,
        layer="destinations",
        driver="GPKG",
    )

    print()
    print("=== DESTINATION CANDIDATES ===")
    print(f"Total candidates: {len(candidates)}")

    print("\nBy source layer:")
    print(
        candidates.groupby("source_layer")
        .size()
        .to_string()
    )

    print("\nBy category:")
    print(
        candidates.groupby(
            ["category", "subcategory"]
        )
        .size()
        .to_string()
    )

    print(f"\nSaved: {output}")


if __name__ == "__main__":
    main()
