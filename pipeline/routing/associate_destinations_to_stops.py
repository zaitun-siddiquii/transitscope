from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.spatial import cKDTree


DESTINATIONS_FILE = Path(
    "data/processed/destinations/final_destinations.gpkg"
)

STOPS_FILE = Path(
    "data/processed/routing/pune_stops_4123.csv"
)

OUTPUT_FILE = Path(
    "data/processed/routing/destination_stop_candidates_5.csv"
)

K = 5
MAX_DISTANCE_M = 800.0


def main():
    print("Loading destinations...")
    destinations = gpd.read_file(
        DESTINATIONS_FILE,
        layer="destinations",
    )

    print("Loading PMPML stops...")
    stops = pd.read_csv(STOPS_FILE)

    if len(destinations) != 1869:
        raise ValueError(
            f"Expected 1869 destinations, found {len(destinations)}"
        )

    if len(stops) != 4123:
        raise ValueError(
            f"Expected 4123 stops, found {len(stops)}"
        )

    if stops["gtfsId"].duplicated().any():
        raise ValueError("Duplicate GTFS stop IDs found.")

    # --------------------------------------------------------
    # Project to UTM Zone 43N so coordinates are in metres.
    # --------------------------------------------------------

    destinations_m = destinations.to_crs("EPSG:32643")

    stops_gdf = gpd.GeoDataFrame(
        stops.copy(),
        geometry=gpd.points_from_xy(
            stops["lon"],
            stops["lat"],
        ),
        crs="EPSG:4326",
    )

    stops_m = stops_gdf.to_crs("EPSG:32643")

    # --------------------------------------------------------
    # Build KD-tree from stop coordinates.
    # --------------------------------------------------------

    stop_xy = np.column_stack(
        [
            stops_m.geometry.x.to_numpy(),
            stops_m.geometry.y.to_numpy(),
        ]
    )

    destination_xy = np.column_stack(
        [
            destinations_m.geometry.x.to_numpy(),
            destinations_m.geometry.y.to_numpy(),
        ]
    )

    print("Building KD-tree...")
    tree = cKDTree(stop_xy)

    print("Finding 5 nearest stops for each destination...")

    distances, indices = tree.query(
        destination_xy,
        k=K,
        workers=-1,
    )

    # --------------------------------------------------------
    # Normalize shape for K=5.
    # --------------------------------------------------------

    if distances.ndim == 1:
        distances = distances[:, np.newaxis]
        indices = indices[:, np.newaxis]

    rows = []

    for i in range(len(destinations)):

        destination = destinations.iloc[i]

        for rank in range(K):

            distance = float(distances[i, rank])
            stop_index = int(indices[i, rank])

            # Ignore neighbors beyond our candidate radius.
            if not np.isfinite(distance):
                continue

            if distance > MAX_DISTANCE_M:
                continue

            stop = stops.iloc[stop_index]

            rows.append(
                {
                    "destination_id": destination[
                        "destination_id"
                    ],
                    "destination_name": destination[
                        "name"
                    ],
                    "category": destination[
                        "category"
                    ],
                    "subcategory": destination[
                        "subcategory"
                    ],
                    "stop_id": stop["gtfsId"],
                    "stop_name": stop["name"],
                    "stop_lat": float(stop["lat"]),
                    "stop_lon": float(stop["lon"]),
                    "straight_line_distance_m": distance,
                    "rank": rank + 1,
                }
            )

    result = pd.DataFrame(rows)

    if result.empty:
        raise RuntimeError(
            "No destination-stop candidates were found."
        )

    result = result.drop_duplicates(
        subset=[
            "destination_id",
            "stop_id",
        ]
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8",
    )

    destinations_with_candidates = (
        result["destination_id"].nunique()
    )

    destinations_without_candidates = (
        len(destinations)
        - destinations_with_candidates
    )

    print()
    print("=== DESTINATION ? STOP CANDIDATES (KD-TREE) ===")
    print(f"Destinations:                    {len(destinations)}")
    print(f"Stops:                           {len(stops)}")
    print(f"Associations:                    {len(result)}")
    print(
        "Destinations with candidates:    "
        f"{destinations_with_candidates}"
    )
    print(
        "Destinations without candidates: "
        f"{destinations_without_candidates}"
    )
    print(
        "Mean straight-line distance:     "
        f"{result['straight_line_distance_m'].mean():.1f} m"
    )
    print(
        "Median straight-line distance:   "
        f"{result['straight_line_distance_m'].median():.1f} m"
    )
    print(
        "Maximum straight-line distance:  "
        f"{result['straight_line_distance_m'].max():.1f} m"
    )
    print()
    print("Candidates by rank:")
    print(
        result["rank"]
        .value_counts()
        .sort_index()
        .to_string()
    )
    print()
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
