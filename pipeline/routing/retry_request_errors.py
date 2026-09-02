from pathlib import Path
import csv
import json

import geopandas as gpd
import pandas as pd
from shapely.geometry import shape

from pipeline.routing.build_routing_matrix import route


# ============================================================
# FILES
# ============================================================

MATRIX_FILE = Path(
    "data/processed/routing/accessibility_matrix_full.csv"
)

BACKUP_FILE = Path(
    "data/processed/routing/accessibility_matrix_full_before_retry.csv"
)

ORIGINS_FILE = Path(
    "data/processed/population/ward_origins.geojson"
)

DESTINATIONS_FILE = Path(
    "data/processed/destinations/final_destinations.csv"
)


# ============================================================
# LOAD ORIGINS
# ============================================================

def load_origins():

    with open(ORIGINS_FILE, "r", encoding="utf-8") as f:
        geojson = json.load(f)

    origins = gpd.GeoDataFrame(
        [
            {
                **feature["properties"],
                "geometry": shape(feature["geometry"]),
            }
            for feature in geojson["features"]
        ],
        crs="EPSG:4326",
    )

    origins["ward_id"] = (
        origins["ward_id"]
        .astype(str)
        .str.strip()
    )

    return origins


# ============================================================
# MAIN
# ============================================================

def main():

    print("Loading master matrix...")

    df = pd.read_csv(MATRIX_FILE)

    failed = df[
        df["status"] == "REQUEST_ERROR"
    ].copy()

    print()
    print("=== REQUEST ERROR RETRY ===")
    print(f"Request errors found: {len(failed)}")

    if failed.empty:
        print("Nothing to retry.")
        return

    print("Creating backup...")

    df.to_csv(
        BACKUP_FILE,
        index=False,
        encoding="utf-8",
    )

    origins = load_origins()

    destinations = pd.read_csv(
        DESTINATIONS_FILE
    )

    origins_by_id = {
        str(row["ward_id"]): row.geometry
        for _, row in origins.iterrows()
    }

    destinations_by_id = {
        str(row["destination_id"]): row
        for _, row in destinations.iterrows()
    }

    recovered = 0
    still_failed = 0

    for position, (index, row) in enumerate(
        failed.iterrows(),
        start=1,
    ):

        ward_id = str(row["ward_id"])
        destination_id = str(row["destination_id"])

        print(
            f"[{position}/{len(failed)}] "
            f"Ward {ward_id} → "
            f"{destination_id} | "
            f"{row['destination_name']}"
        )

        origin = origins_by_id.get(ward_id)
        destination = destinations_by_id.get(destination_id)

        if origin is None or destination is None:

            df.at[index, "status"] = "REQUEST_ERROR"
            df.at[index, "error"] = (
                "Retry input lookup failed."
            )

            still_failed += 1
            continue

        try:

            result = route(
                origin_lat=float(origin.y),
                origin_lon=float(origin.x),
                destination_lat=float(
                    destination["latitude"]
                ),
                destination_lon=float(
                    destination["longitude"]
                ),
            )

        except Exception as exc:

            result = {
                "status": "REQUEST_ERROR",
                "error": repr(exc),
            }

        df.at[index, "status"] = result["status"]
        df.at[index, "error"] = result.get(
            "error",
            "",
        )

        if result["status"] == "OK":

            df.at[index, "start"] = result.get(
                "start"
            )

            df.at[index, "end"] = result.get(
                "end"
            )

            df.at[index, "duration_seconds"] = result.get(
                "duration_seconds"
            )

            df.at[index, "transfers"] = result.get(
                "transfers"
            )

            df.at[index, "walk_distance_m"] = result.get(
                "walk_distance_m"
            )

            df.at[index, "walk_time_seconds"] = result.get(
                "walk_time_seconds"
            )

            df.at[index, "waiting_time_seconds"] = result.get(
                "waiting_time_seconds"
            )

            recovered += 1

        else:

            # Clear itinerary fields if retry returned
            # a non-successful routing result.
            for column in [
                "start",
                "end",
                "duration_seconds",
                "transfers",
                "walk_distance_m",
                "walk_time_seconds",
                "waiting_time_seconds",
            ]:
                df.at[index, column] = None

            still_failed += 1

        # Persist progress after every retry.
        df.to_csv(
            MATRIX_FILE,
            index=False,
            encoding="utf-8",
        )

    print()
    print("=== RETRY COMPLETE ===")
    print(f"Recovered:        {recovered}")
    print(f"Still unresolved: {still_failed}")
    print(f"Backup:           {BACKUP_FILE}")
    print(f"Master matrix:    {MATRIX_FILE}")


if __name__ == "__main__":
    main()