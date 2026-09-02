from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd


GTFS_FILE = Path(
    "routing/otp/data/pmpml_gtfs_2026-08-28.zip"
)

OUTPUT_FILE = Path(
    "data/processed/routing/pmpml_transit_edges.csv"
)


def time_to_seconds(value: str) -> int | None:
    if pd.isna(value):
        return None

    text = str(value).strip()

    if not text:
        return None

    parts = text.split(":")

    if len(parts) != 3:
        return None

    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = int(parts[2])

    return (
        hours * 3600
        + minutes * 60
        + seconds
    )


def main() -> None:

    print("Reading GTFS...")

    with zipfile.ZipFile(GTFS_FILE) as z:

        trips = pd.read_csv(
            z.open("trips.txt"),
            dtype=str,
        )

        stop_times = pd.read_csv(
            z.open("stop_times.txt"),
            dtype={
                "trip_id": str,
                "stop_id": str,
                "stop_sequence": str,
            },
        )

        routes = pd.read_csv(
            z.open("routes.txt"),
            dtype=str,
        )

    print(
        f"Trips: {len(trips):,}"
    )

    print(
        f"Stop-time rows: {len(stop_times):,}"
    )

    # ---------------------------------------------------------
    # Normalize stop sequence.
    # ---------------------------------------------------------

    stop_times["stop_sequence"] = pd.to_numeric(
        stop_times["stop_sequence"],
        errors="coerce",
    )

    stop_times = stop_times.dropna(
        subset=["trip_id", "stop_id", "stop_sequence"]
    )

    stop_times = stop_times.sort_values(
        [
            "trip_id",
            "stop_sequence",
        ]
    )

    # ---------------------------------------------------------
    # Previous stop within each trip.
    # ---------------------------------------------------------

    stop_times["from_stop_id"] = (
        stop_times
        .groupby("trip_id")["stop_id"]
        .shift(1)
    )

    stop_times["from_departure"] = (
        stop_times
        .groupby("trip_id")["departure_time"]
        .shift(1)
    )

    stop_times["from_arrival"] = (
        stop_times
        .groupby("trip_id")["arrival_time"]
        .shift(1)
    )

    # ---------------------------------------------------------
    # Keep actual consecutive stop pairs.
    # ---------------------------------------------------------

    edges = stop_times[
        stop_times["from_stop_id"].notna()
    ].copy()

    # ---------------------------------------------------------
    # Convert GTFS times to seconds.
    # ---------------------------------------------------------

    print(
        "Converting timetable times..."
    )

    edges["departure_seconds"] = (
        edges["departure_time"]
        .map(time_to_seconds)
    )

    edges["arrival_seconds"] = (
        edges["arrival_time"]
        .map(time_to_seconds)
    )

    edges["from_departure_seconds"] = (
        edges["from_departure"]
        .map(time_to_seconds)
    )

    edges["from_arrival_seconds"] = (
        edges["from_arrival"]
        .map(time_to_seconds)
    )

    # ---------------------------------------------------------
    # Join route information.
    # ---------------------------------------------------------

    edges = edges.merge(
        trips[
            [
                "trip_id",
                "route_id",
                "service_id",
                "direction_id",
            ]
        ],
        on="trip_id",
        how="left",
        validate="many_to_one",
    )

    edges = edges.merge(
        routes[
            [
                "route_id",
                "route_short_name",
                "route_long_name",
            ]
        ],
        on="route_id",
        how="left",
        validate="many_to_one",
    )

    # ---------------------------------------------------------
    # Travel time between consecutive stops.
    # ---------------------------------------------------------

    edges["in_vehicle_seconds"] = (
        edges["arrival_seconds"]
        - edges["from_departure_seconds"]
    )

    # Keep only valid non-negative durations.
    edges = edges[
        edges["in_vehicle_seconds"].notna()
        & (edges["in_vehicle_seconds"] >= 0)
    ].copy()

    # ---------------------------------------------------------
    # Select useful fields.
    # ---------------------------------------------------------

    edges = edges[
        [
            "trip_id",
            "route_id",
            "route_short_name",
            "route_long_name",
            "service_id",
            "direction_id",
            "from_stop_id",
            "stop_id",
            "from_departure_seconds",
            "departure_seconds",
            "from_arrival_seconds",
            "arrival_seconds",
            "in_vehicle_seconds",
        ]
    ].copy()

    edges = edges.rename(
        columns={
            "stop_id": "to_stop_id",
        }
    )

    # ---------------------------------------------------------
    # Basic validation.
    # ---------------------------------------------------------

    print()
    print(
        "=== PMPML TRANSIT EDGE GRAPH ==="
    )

    print(
        f"Edges:               {len(edges):,}"
    )

    print(
        f"Unique trips:        "
        f"{edges['trip_id'].nunique():,}"
    )

    print(
        f"Unique routes:       "
        f"{edges['route_id'].nunique():,}"
    )

    print(
        f"From stops:          "
        f"{edges['from_stop_id'].nunique():,}"
    )

    print(
        f"To stops:            "
        f"{edges['to_stop_id'].nunique():,}"
    )

    print(
        f"Median ride segment: "
        f"{edges['in_vehicle_seconds'].median():.1f} s"
    )

    print(
        f"Mean ride segment:   "
        f"{edges['in_vehicle_seconds'].mean():.1f} s"
    )

    print(
        f"Maximum ride segment:"
        f" {edges['in_vehicle_seconds'].max():.1f} s"
    )

    # ---------------------------------------------------------
    # Save.
    # ---------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    edges.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print()
    print(
        f"Saved: {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()