from pathlib import Path

import geopandas as gpd
import pandas as pd


INPUT = Path(
    "data/processed/destinations/final_destinations.gpkg"
)

OUTPUT = Path(
    "data/processed/destinations/analysis_destinations_50.gpkg"
)

TARGET = 50
RANDOM_SEED = 42


def main():
    g = gpd.read_file(
        INPUT,
        layer="destinations",
    )

    if len(g) != 1869:
        raise ValueError(
            f"Expected 1869 destinations, found {len(g)}"
        )

    # Proportional allocation across destination types.
    counts = (
        g["subcategory"]
        .value_counts()
    )

    allocation = (
        counts / counts.sum() * TARGET
    ).round().astype(int)

    # Fix rounding so the total is exactly TARGET.
    while allocation.sum() < TARGET:
        allocation[
            counts.idxmax()
        ] += 1

    while allocation.sum() > TARGET:
        largest = allocation[
            allocation > 0
        ].idxmax()
        allocation[largest] -= 1

    parts = []

    for subcategory, n in allocation.items():
        group = g[
            g["subcategory"] == subcategory
        ]

        n = min(n, len(group))

        parts.append(
            group.sample(
                n=n,
                random_state=RANDOM_SEED,
            )
        )

    result = pd.concat(
        parts,
        ignore_index=True,
    )

    result = gpd.GeoDataFrame(
        result,
        geometry="geometry",
        crs=g.crs,
    )

    if len(result) != TARGET:
        raise ValueError(
            f"Expected {TARGET}, got {len(result)}"
        )

    result.to_file(
        OUTPUT,
        layer="destinations",
        driver="GPKG",
    )

    print("=== ANALYSIS DESTINATION SAMPLE ===")
    print(f"Total: {len(result)}")
    print()
    print(
        result["subcategory"]
        .value_counts()
        .sort_index()
        .to_string()
    )
    print()
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
