from pathlib import Path
import re
import geopandas as gpd
import pandas as pd


INPUT = Path(
    "data/processed/destinations/osm_destination_candidates.gpkg"
)

OUTPUT = Path(
    "data/processed/destinations/final_destinations.gpkg"
)

PRIMARY = {
    ("healthcare", "hospital"),
    ("healthcare", "clinic"),
    ("education", "school"),
    ("education", "kindergarten"),
    ("education", "college"),
    ("education", "university"),
}


def normalize_name(value):
    value = "" if pd.isna(value) else str(value)
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def main():
    gdf = gpd.read_file(
        INPUT,
        layer="destinations",
    )

    print(f"Raw candidates: {len(gdf)}")

    # Keep only the primary destination categories.
    gdf = gdf[
        gdf.apply(
            lambda r: (r["category"], r["subcategory"]) in PRIMARY,
            axis=1,
        )
    ].copy()

    print(f"Primary candidates: {len(gdf)}")

    # Normalize names for duplicate detection.
    gdf["name_clean"] = gdf["name"].apply(normalize_name)

    # Coordinate key at roughly millimetre precision in WGS84 is NOT
    # appropriate for distance, so use a projected CRS for exact location
    # clustering.
    metric = gdf.to_crs("EPSG:32643")

    coords = metric.geometry
    gdf["x_m"] = coords.x.round(1)
    gdf["y_m"] = coords.y.round(1)

    # Exact same facility location + same category/subcategory.
    duplicate_key = [
        "category",
        "subcategory",
        "x_m",
        "y_m",
    ]

    before = len(gdf)

    # Prefer named records over unnamed records.
    gdf["has_name"] = gdf["name_clean"].ne("")

    gdf = (
        gdf.sort_values(
            ["has_name", "name_clean"],
            ascending=[False, True],
        )
        .drop_duplicates(
            subset=duplicate_key,
            keep="first",
        )
        .copy()
    )

    exact_removed = before - len(gdf)

    print(f"Exact-location duplicates removed: {exact_removed}")
    print(f"Remaining destinations: {len(gdf)}")

    # Final destination ID.
    gdf = gdf.reset_index(drop=True)
    gdf["destination_id"] = [
        f"OSM-{i:06d}"
        for i in range(1, len(gdf) + 1)
    ]

    # Coordinates for routing / APIs.
    gdf["longitude"] = gdf.geometry.x
    gdf["latitude"] = gdf.geometry.y

    final = gdf[
        [
            "destination_id",
            "osm_id",
            "name",
            "category",
            "subcategory",
            "source_layer",
            "latitude",
            "longitude",
            "geometry",
        ]
    ].copy()

    final = gpd.GeoDataFrame(
        final,
        geometry="geometry",
        crs="EPSG:4326",
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    final.to_file(
        OUTPUT,
        layer="destinations",
        driver="GPKG",
    )

    # Also save a simple CSV for inspection.
    csv_output = OUTPUT.with_suffix(".csv")
    final.drop(columns="geometry").to_csv(
        csv_output,
        index=False,
    )

    print()
    print("=== FINAL DESTINATIONS ===")
    print(f"Total: {len(final)}")
    print()
    print(final.groupby(
        ["category", "subcategory"]
    ).size().to_string())
    print()
    print(f"GeoPackage: {OUTPUT}")
    print(f"CSV:        {csv_output}")


if __name__ == "__main__":
    main()
