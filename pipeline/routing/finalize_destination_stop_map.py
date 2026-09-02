from pathlib import Path

import pandas as pd


INPUT = Path(
    "data/processed/routing/destination_stop_candidates_5.csv"
)

OUTPUT = Path(
    "data/processed/routing/destination_stop_candidates_final.csv"
)

MAX_DISTANCE_M = 800
MAX_RANK = 3


def main():
    df = pd.read_csv(INPUT)

    required = {
        "destination_id",
        "destination_name",
        "category",
        "subcategory",
        "stop_id",
        "stop_name",
        "stop_lat",
        "stop_lon",
        "straight_line_distance_m",
        "rank",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    df["rank"] = pd.to_numeric(
        df["rank"],
        errors="coerce",
    )

    df["straight_line_distance_m"] = pd.to_numeric(
        df["straight_line_distance_m"],
        errors="coerce",
    )

    final = df[
        (df["rank"] <= MAX_RANK)
        & (
            df["straight_line_distance_m"]
            <= MAX_DISTANCE_M
        )
    ].copy()

    final = final.sort_values(
        [
            "destination_id",
            "rank",
            "straight_line_distance_m",
        ]
    )

    final = final.drop_duplicates(
        subset=[
            "destination_id",
            "stop_id",
        ]
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    final.to_csv(
        OUTPUT,
        index=False,
        encoding="utf-8",
    )

    destination_ids = set(
        final["destination_id"]
    )

    print("=== FINAL DESTINATION ? STOP MAP ===")
    print(
        f"Input associations:          {len(df)}"
    )
    print(
        f"Final associations:          {len(final)}"
    )
    print(
        f"Destinations represented:     "
        f"{len(destination_ids)}"
    )
    print(
        f"Destinations without mapping: "
        f"{1869 - len(destination_ids)}"
    )
    print(
        f"Unique stops used:            "
        f"{final['stop_id'].nunique()}"
    )
    print(
        f"Mean straight-line distance:  "
        f"{final['straight_line_distance_m'].mean():.1f} m"
    )
    print(
        f"Median distance:              "
        f"{final['straight_line_distance_m'].median():.1f} m"
    )
    print(
        f"Maximum distance:             "
        f"{final['straight_line_distance_m'].max():.1f} m"
    )

    print("\nAssociations by rank:")
    print(
        final["rank"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print(f"\nSaved: {OUTPUT}")


if __name__ == "__main__":
    main()
