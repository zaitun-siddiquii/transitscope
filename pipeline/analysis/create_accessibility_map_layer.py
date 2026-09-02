from pathlib import Path

import geopandas as gpd
import pandas as pd


ACCESS_FILE = Path(
    "data/processed/analysis/ward_network_accessibility_final.csv"
)

WARD_FILE = Path(
    "data/processed/population/ward_origins.geojson"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_accessibility_map.geojson"
)


def main() -> None:

    print("Loading accessibility results...")
    access = pd.read_csv(ACCESS_FILE)

    print("Loading ward geometries...")
    wards = gpd.read_file(WARD_FILE)

    # ---------------------------------------------------------
    # Normalize IDs.
    # ---------------------------------------------------------

    access["ward_id"] = (
        access["ward_id"]
        .astype(str)
        .str.strip()
    )

    wards["ward_id"] = (
        wards["ward_id"]
        .astype(str)
        .str.strip()
    )

    # ---------------------------------------------------------
    # Keep useful ward fields.
    # ---------------------------------------------------------

    ward_columns = [
        "ward_id",
        "Name1",
        "geometry",
    ]

    missing = [
        col
        for col in ward_columns
        if col not in wards.columns
    ]

    if missing:
        raise ValueError(
            f"Missing ward columns: {missing}"
        )

    wards = wards[ward_columns].copy()

    wards = wards.rename(
        columns={
            "Name1": "ward_name",
        }
    )

    # ---------------------------------------------------------
    # Merge.
    # ---------------------------------------------------------

    result = wards.merge(
        access,
        on="ward_id",
        how="left",
        validate="one_to_one",
    )

    if len(result) != 58:
        raise ValueError(
            f"Expected 58 wards, got {len(result)}"
        )

    if result[
        "network_accessibility_score"
    ].isna().any():
        missing_ids = result.loc[
            result[
                "network_accessibility_score"
            ].isna(),
            "ward_id",
        ].tolist()

        raise ValueError(
            f"Wards missing accessibility results: "
            f"{missing_ids}"
        )

    # ---------------------------------------------------------
    # Create simple priority classification.
    #
    # Lower accessibility = higher priority.
    # These are relative classes for visualization.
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

    def classify_priority(value: float) -> str:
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
        .apply(classify_priority)
    )

    # ---------------------------------------------------------
    # Population-weighted 45-minute deficit indicator.
    #
    # IMPORTANT:
    # This is a modeled priority indicator, not a literal
    # count of people unable to reach transit.
    # ---------------------------------------------------------

    result["access_deficit_45m"] = (
        100
        - result["network_pct_45m"]
    )

    result["population_weighted_deficit"] = (
        result["population_2025"]
        * result["access_deficit_45m"]
        / 100
    )

    # ---------------------------------------------------------
    # Save GeoJSON.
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
    # Summary.
    # ---------------------------------------------------------

    print()
    print("=== ACCESSIBILITY MAP LAYER ===")
    print(f"Wards: {len(result)}")
    print(
        "Total population: "
        f"{result['population_2025'].sum():,.0f}"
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
    print("Lowest-access wards:")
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
        .sort_values(
            "network_accessibility_score"
        )
        .head(10)
        .to_string(index=False)
    )

    print()
    print("Highest population-weighted deficit:")
    print(
        result[
            [
                "ward_id",
                "ward_name",
                "population_2025",
                "network_pct_45m",
                "population_weighted_deficit",
            ]
        ]
        .sort_values(
            "population_weighted_deficit",
            ascending=False,
        )
        .head(10)
        .to_string(index=False)
    )

    print()
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()