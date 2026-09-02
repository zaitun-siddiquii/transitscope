from pathlib import Path

import pandas as pd


INPUT = Path(
    "data/processed/routing/ward_stop_accessibility.csv"
)

OUTPUT = Path(
    "data/processed/routing/cleaned_ward_stop_accessibility.csv"
)


def classify_row(row: pd.Series) -> str:
    status = str(row.get("status", "")).strip()
    error = str(row.get("error", "")).strip()

    if status == "OK":
        return "OK"

    if status == "NO_TRANSIT_ITINERARY":
        return "NO_TRANSIT"

    if status == "REQUEST_ERROR":
        return "REQUEST_FAILED"

    if status == "ROUTING_ERROR":
        if "NO_TRANSIT_CONNECTION_IN_SEARCH_WINDOW" in error:
            return "NO_TRANSIT"

        return "ROUTING_ERROR"

    return "UNKNOWN"


def main() -> None:
    df = pd.read_csv(INPUT)

    print("=== CLEANING WARD → STOP MATRIX ===")
    print(f"Input rows: {len(df)}")

    if len(df) != 11600:
        raise ValueError(
            f"Expected 11600 rows, found {len(df)}"
        )

    df["clean_status"] = df.apply(
        classify_row,
        axis=1,
    )

    df["duration_seconds"] = pd.to_numeric(
        df["duration_seconds"],
        errors="coerce",
    )

    df["duration_minutes"] = (
        df["duration_seconds"] / 60.0
    )

    df["transfers"] = pd.to_numeric(
        df["transfers"],
        errors="coerce",
    )

    df["walk_distance_m"] = pd.to_numeric(
        df["walk_distance_m"],
        errors="coerce",
    )

    df["walk_time_seconds"] = pd.to_numeric(
        df["walk_time_seconds"],
        errors="coerce",
    )

    df["waiting_time_seconds"] = pd.to_numeric(
        df["waiting_time_seconds"],
        errors="coerce",
    )

    # Reachability flags.
    df["reachable_30m"] = (
        (df["clean_status"] == "OK")
        & (df["duration_minutes"] <= 30)
    )

    df["reachable_45m"] = (
        (df["clean_status"] == "OK")
        & (df["duration_minutes"] <= 45)
    )

    df["reachable_60m"] = (
        (df["clean_status"] == "OK")
        & (df["duration_minutes"] <= 60)
    )

    # Preserve only useful analytical columns.
    output_columns = [
        "ward_id",
        "analysis_stop_id",
        "gtfs_stop_id",
        "stop_name",
        "departure_time",
        "status",
        "clean_status",
        "error",
        "start",
        "end",
        "duration_seconds",
        "duration_minutes",
        "transfers",
        "walk_distance_m",
        "walk_time_seconds",
        "waiting_time_seconds",
        "reachable_30m",
        "reachable_45m",
        "reachable_60m",
    ]

    df = df[output_columns]

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT,
        index=False,
    )

    print()
    print("Clean status:")
    print(
        df["clean_status"]
        .value_counts()
        .to_string()
    )

    print()
    print("Reachable pairs:")
    print(
        pd.Series(
            {
                "reachable_30m": int(
                    df["reachable_30m"].sum()
                ),
                "reachable_45m": int(
                    df["reachable_45m"].sum()
                ),
                "reachable_60m": int(
                    df["reachable_60m"].sum()
                ),
            }
        ).to_string()
    )

    print()
    print(
        "Successful routes with travel time:"
    )

    successful = df[
        df["clean_status"] == "OK"
    ]

    print(
        successful[
            "duration_minutes"
        ].describe().to_string()
    )

    print()
    print(
        f"Saved: {OUTPUT}"
    )


if __name__ == "__main__":
    main()