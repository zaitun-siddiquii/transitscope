from pathlib import Path

import pandas as pd


INPUT = Path(
    "data/processed/routing/ward_stop_accessibility.csv"
)

OUTPUT_ERRORS = Path(
    "data/processed/routing/routing_errors.csv"
)

OUTPUT_SUMMARY = Path(
    "data/processed/routing/routing_matrix_summary.csv"
)


def main() -> None:
    df = pd.read_csv(INPUT)

    print("=== ROUTING MATRIX AUDIT ===")
    print(f"Rows: {len(df)}")
    print(f"Wards: {df['ward_id'].nunique()}")
    print(
        f"Analysis stops: "
        f"{df['analysis_stop_id'].nunique()}"
    )

    print("\nStatus:")
    print(
        df["status"]
        .value_counts(dropna=False)
        .to_string()
    )

    # -----------------------------------------------------
    # Extract routing/request errors.
    # -----------------------------------------------------

    errors = df[
        df["status"].isin(
            ["ROUTING_ERROR", "REQUEST_ERROR"]
        )
    ].copy()

    errors.to_csv(
        OUTPUT_ERRORS,
        index=False,
    )

    print(
        f"\nActual error rows: {len(errors)}"
    )

    if not errors.empty:

        print("\nErrors by type:")
        print(
            errors["status"]
            .value_counts()
            .to_string()
        )

        print("\nErrors by ward:")
        print(
            errors["ward_id"]
            .value_counts()
            .sort_index()
            .to_string()
        )

        print("\nError details:")
        print(
            errors[
                [
                    "ward_id",
                    "analysis_stop_id",
                    "gtfs_stop_id",
                    "stop_name",
                    "status",
                    "error",
                ]
            ]
            .to_string(index=False)
        )

    # -----------------------------------------------------
    # Successful routing statistics.
    # -----------------------------------------------------

    ok = df[df["status"] == "OK"].copy()

    if not ok.empty:

        numeric_columns = [
            "duration_seconds",
            "transfers",
            "walk_distance_m",
            "walk_time_seconds",
            "waiting_time_seconds",
        ]

        for col in numeric_columns:
            ok[col] = pd.to_numeric(
                ok[col],
                errors="coerce",
            )

        ok["duration_minutes"] = (
            ok["duration_seconds"] / 60
        )

        summary = ok[
            numeric_columns + ["duration_minutes"]
        ].describe()

        print("\nSuccessful route statistics:")
        print(summary.to_string())

    # -----------------------------------------------------
    # Ward-level status summary.
    # -----------------------------------------------------

    ward_summary = (
        df.groupby(["ward_id", "status"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    ward_summary.to_csv(
        OUTPUT_SUMMARY,
        index=False,
    )

    print(
        f"\nSaved error details: {OUTPUT_ERRORS}"
    )
    print(
        f"Saved ward summary:  {OUTPUT_SUMMARY}"
    )


if __name__ == "__main__":
    main()