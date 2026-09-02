from pathlib import Path

import pandas as pd


INPUT = Path(
    "data/processed/routing/pmpml_transit_edges.csv"
)

OUTPUT = Path(
    "data/processed/analysis/gtfs_edge_outliers.csv"
)


def main() -> None:

    print("Loading PMPML transit edges...")

    df = pd.read_csv(INPUT)

    df["in_vehicle_seconds"] = pd.to_numeric(
        df["in_vehicle_seconds"],
        errors="coerce",
    )

    df["from_departure_seconds"] = pd.to_numeric(
        df["from_departure_seconds"],
        errors="coerce",
    )

    df["departure_seconds"] = pd.to_numeric(
        df["departure_seconds"],
        errors="coerce",
    )

    df["arrival_seconds"] = pd.to_numeric(
        df["arrival_seconds"],
        errors="coerce",
    )

    # ---------------------------------------------------------
    # Basic statistics.
    # ---------------------------------------------------------

    print()
    print("=== GTFS EDGE AUDIT ===")
    print(f"Rows: {len(df):,}")

    print()
    print("Segment duration statistics:")
    print(
        (
            df["in_vehicle_seconds"] / 60
        ).describe().to_string()
    )

    # ---------------------------------------------------------
    # Long consecutive-stop segments.
    # ---------------------------------------------------------

    long_edges = df[
        df["in_vehicle_seconds"] > 30 * 60
    ].copy()

    long_edges["duration_minutes"] = (
        long_edges["in_vehicle_seconds"] / 60
    )

    long_edges = long_edges.sort_values(
        "duration_minutes",
        ascending=False,
    )

    print()
    print(
        "Segments >30 minutes:"
    )
    print(
        f"Count: {len(long_edges):,}"
    )

    print()
    print(
        long_edges[
            [
                "trip_id",
                "route_id",
                "route_short_name",
                "from_stop_id",
                "to_stop_id",
                "from_departure_seconds",
                "arrival_seconds",
                "duration_minutes",
            ]
        ]
        .head(25)
        .to_string(index=False)
    )

    # ---------------------------------------------------------
    # Very long segments.
    # ---------------------------------------------------------

    extreme = df[
        df["in_vehicle_seconds"] > 60 * 60
    ].copy()

    extreme["duration_minutes"] = (
        extreme["in_vehicle_seconds"] / 60
    )

    print()
    print(
        "Segments >60 minutes:"
    )
    print(
        f"Count: {len(extreme):,}"
    )

    if not extreme.empty:

        print()
        print(
            extreme[
                [
                    "trip_id",
                    "route_id",
                    "route_short_name",
                    "from_stop_id",
                    "to_stop_id",
                    "from_departure_seconds",
                    "arrival_seconds",
                    "duration_minutes",
                ]
            ]
            .head(25)
            .to_string(index=False)
        )

    # ---------------------------------------------------------
    # Save outliers.
    # ---------------------------------------------------------

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    long_edges.to_csv(
        OUTPUT,
        index=False,
    )

    print()
    print(
        f"Saved: {OUTPUT}"
    )


if __name__ == "__main__":
    main()