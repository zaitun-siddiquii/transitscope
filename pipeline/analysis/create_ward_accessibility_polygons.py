from pathlib import Path

import geopandas as gpd
import pandas as pd


ACCESS_FILE = Path(
    "data/processed/analysis/ward_network_accessibility_final.csv"
)

WARD_FILE = Path(
    "data/processed/population/pune_pmc_wards_gis_order.geojson"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_accessibility_polygons.geojson"
)


def main() -> None:

    print("Loading accessibility results...")
    access = pd.read_csv(ACCESS_FILE)

    print("Loading PMC ward polygons...")
    wards = gpd.read_file(WARD_FILE)

    print(f"Accessibility rows: {len(access)}")
    print(f"Ward polygon rows: {len(wards)}")

    # ---------------------------------------------------------
    # Normalize the accessibility ward ID.
    # ---------------------------------------------------------

    access["ward_id"] = (
        access["ward_id"]
        .astype(str)
        .str.strip()
    )

    # ---------------------------------------------------------
    # IMPORTANT:
    # The actual ward boundary file uses `wardnum`.
    # Rename it to our common `ward_id`.
    # ---------------------------------------------------------

    wards["ward_id"] = (
        wards["wardnum"]
        .astype(str)
        .str.strip()
    )

    # ---------------------------------------------------------
    # Validate.
    # ---------------------------------------------------------

    if len(access) != 58:
        raise ValueError(
            f"Expected 58 accessibility rows, "
            f"found {len(access)}"
        )

    if len(wards) != 58:
        raise ValueError(
            f"Expected 58 ward polygons, "
            f"found {len(wards)}"
        )

    if access["ward_id"].duplicated().any():
        raise ValueError(
            "Duplicate ward IDs in accessibility data."
        )

    if wards["ward_id"].duplicated().any():
        duplicates = (
            wards.loc[
                wards["ward_id"].duplicated(),
                "ward_id",
            ]
            .tolist()
        )

        raise ValueError(
            f"Duplicate ward IDs in polygon data: "
            f"{duplicates}"
        )

    # ---------------------------------------------------------
    # Use the actual PMC ward name.
    # ---------------------------------------------------------

    wards = wards[
        [
            "ward_id",
            "Name1",
            "Name2",
            "geometry",
        ]
    ].copy()

    wards = wards.rename(
        columns={
            "Name1": "ward_name",
            "Name2": "ward_area_name",
        }
    )

    # ---------------------------------------------------------
    # Merge accessibility onto actual ward polygons.
    # ---------------------------------------------------------

    result = wards.merge(
        access,
        on="ward_id",
        how="left",
        validate="one_to_one",
    )

    if len(result) != 58:
        raise ValueError(
            f"Expected 58 merged wards, "
            f"found {len(result)}"
        )

    missing_access = result[
        "network_accessibility_score"
    ].isna()

    if missing_access.any():
        missing_ids = result.loc[
            missing_access,
            "ward_id",
        ].tolist()

        raise ValueError(
            f"Accessibility missing for wards: "
            f"{missing_ids}"
        )

    # ---------------------------------------------------------
    # Geometry validation.
    # ---------------------------------------------------------

    invalid = (
        ~result.geometry.is_valid
    ).sum()

    print(
        f"Invalid geometries before repair: {invalid}"
    )

    if invalid > 0:
        result.geometry = (
            result.geometry
            .make_valid()
        )

    # ---------------------------------------------------------
    # Relative priority.
    #
    # Lower accessibility = higher priority.
    # This is a visualization classification only.
    # ---------------------------------------------------------

    result["priority_percentile"] = (
        result[
            "network_accessibility_score"
        ]
        .rank(
            method="average",
            pct=True,
            ascending=True,
        )
        * 100
    )

    def priority_label(value: float) -> str:

        if value <= 20:
            return "Very High"

        if value <= 40:
            return "High"

        if value <= 60:
            return "Moderate"

        if value <= 80:
            return "Low"

        return "Very Low"

    result["priority"] = (
        result["priority_percentile"]
        .apply(priority_label)
    )

    # ---------------------------------------------------------
    # Save.
    # ---------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_file(
        OUTPUT_FILE,
        driver="GeoJSON",
    )

    # ---------------------------------------------------------
    # Verify output.
    # ---------------------------------------------------------

    print()
    print(
        "=== WARD ACCESSIBILITY POLYGON LAYER ==="
    )

    print(
        f"Wards: {len(result)}"
    )

    print()
    print("Geometry types:")
    print(
        result.geometry.geom_type
        .value_counts()
        .to_string()
    )

    print()
    print("Priority distribution:")
    print(
        result["priority"]
        .value_counts()
        .reindex(
            [
                "Very High",
                "High",
                "Moderate",
                "Low",
                "Very Low",
            ],
            fill_value=0,
        )
        .to_string()
    )

    print()
    print("Sample:")
    print(
        result[
            [
                "ward_id",
                "ward_name",
                "population_2025",
                "network_pct_30m",
                "network_pct_45m",
                "network_pct_60m",
                "network_accessibility_score",
                "priority",
            ]
        ]
        .sort_values("ward_id")
        .head(5)
        .to_string(index=False)
    )

    print()
    print(
        f"Saved: {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()