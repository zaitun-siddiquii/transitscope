from pathlib import Path

import geopandas as gpd
import pandas as pd
import numpy as np


STOPS_FILE = Path(
    "data/processed/routing/pune_stops_4123.csv"
)

OUTPUT = Path(
    "data/processed/routing/analysis_stops.csv"
)

TARGET_POINTS = 200

# Reproducible selection.
SEED = 42


def main():

    stops = pd.read_csv(STOPS_FILE)

    if len(stops) != 4123:
        raise ValueError(
            f"Expected 4123 stops, found {len(stops)}"
        )

    gdf = gpd.GeoDataFrame(
        stops.copy(),
        geometry=gpd.points_from_xy(
            stops["lon"],
            stops["lat"],
        ),
        crs="EPSG:4326",
    )

    # --------------------------------------------------------
    # Create a regular spatial grid over the study-area stops.
    # One representative stop will be selected per occupied cell.
    # --------------------------------------------------------

    metric = gdf.to_crs("EPSG:32643")

    xmin, ymin, xmax, ymax = metric.total_bounds

    # Grid dimensions chosen to yield approximately 200 cells.
    nx = 14
    ny = 14

    cell_w = (xmax - xmin) / nx
    cell_h = (ymax - ymin) / ny

    metric["grid_x"] = (
        (metric.geometry.x - xmin) / cell_w
    ).astype(int)

    metric["grid_y"] = (
        (metric.geometry.y - ymin) / cell_h
    ).astype(int)

    metric["grid_x"] = metric["grid_x"].clip(
        0, nx - 1
    )

    metric["grid_y"] = metric["grid_y"].clip(
        0, ny - 1
    )

    # --------------------------------------------------------
    # Pick the stop nearest the center of each occupied cell.
    # --------------------------------------------------------

    selected = []

    for (_, _), group in metric.groupby(
        ["grid_x", "grid_y"],
        sort=True,
    ):

        cx = xmin + (
            group["grid_x"].iloc[0] + 0.5
        ) * cell_w

        cy = ymin + (
            group["grid_y"].iloc[0] + 0.5
        ) * cell_h

        distances = (
            (group.geometry.x - cx) ** 2
            + (group.geometry.y - cy) ** 2
        )

        selected.append(
            group.loc[distances.idxmin()]
        )

    result = gpd.GeoDataFrame(
        selected,
        geometry="geometry",
        crs="EPSG:32643",
    ).to_crs("EPSG:4326")

    # --------------------------------------------------------
    # If the grid gives fewer than TARGET_POINTS, fill from a
    # reproducible random sample of the remaining stops.
    # --------------------------------------------------------

    if len(result) < TARGET_POINTS:

        selected_ids = set(
            result["gtfsId"]
        )

        remaining = gdf[
            ~gdf["gtfsId"].isin(selected_ids)
        ]

        extra_n = min(
            TARGET_POINTS - len(result),
            len(remaining),
        )

        extra = remaining.sample(
            n=extra_n,
            random_state=SEED,
        )

        result = pd.concat(
            [result, extra],
            ignore_index=True,
        )

        result = gpd.GeoDataFrame(
            result,
            geometry="geometry",
            crs="EPSG:4326",
        )

    elif len(result) > TARGET_POINTS:

        result = result.sample(
            n=TARGET_POINTS,
            random_state=SEED,
        ).reset_index(drop=True)

    # --------------------------------------------------------
    # Final fields.
    # --------------------------------------------------------

    result = result[
        [
            "gtfsId",
            "name",
            "lat",
            "lon",
            "locationType",
            "geometry",
        ]
    ].copy()

    result["analysis_stop_id"] = [
        f"STOP-{i:04d}"
        for i in range(1, len(result) + 1)
    ]

    result = result[
        [
            "analysis_stop_id",
            "gtfsId",
            "name",
            "lat",
            "lon",
            "locationType",
            "geometry",
        ]
    ]

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(
        OUTPUT,
        index=False,
    )

    print("=== ANALYSIS STOP SET ===")
    print(f"Source stops:        {len(gdf)}")
    print(f"Analysis stops:      {len(result)}")
    print(
        f"Unique GTFS IDs:     "
        f"{result['gtfsId'].nunique()}"
    )
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
