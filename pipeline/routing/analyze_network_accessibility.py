from pathlib import Path

import pandas as pd


INPUT = Path(
    "data/processed/routing/cleaned_ward_stop_accessibility.csv"
)

OUTPUT = Path(
    "data/processed/analysis/ward_network_accessibility.csv"
)

OUTLIERS = Path(
    "data/processed/analysis/routing_outliers.csv"
)


def main() -> None:

    df = pd.read_csv(INPUT)

    ok = df[
        df["clean_status"] == "OK"
    ].copy()

    ok["duration_minutes"] = pd.to_numeric(
        ok["duration_minutes"],
        errors="coerce",
    )

    # --------------------------------------------------
    # Flag suspicious itineraries.
    # --------------------------------------------------

    outliers = ok[
        ok["duration_minutes"] > 180
    ].copy()

    OUTLIERS.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    outliers.to_csv(
        OUTLIERS,
        index=False,
    )

    print("=== ROUTING OUTLIER CHECK ===")
    print(f"Successful routes: {len(ok)}")
    print(f"Routes >180 minutes: {len(outliers)}")

    if not outliers.empty:
        print()
        print(
            outliers[
                [
                    "ward_id",
                    "analysis_stop_id",
                    "gtfs_stop_id",
                    "stop_name",
                    "duration_minutes",
                    "transfers",
                    "walk_distance_m",
                    "waiting_time_seconds",
                ]
            ]
            .sort_values(
                "duration_minutes",
                ascending=False,
            )
            .head(20)
            .to_string(index=False)
        )

    # --------------------------------------------------
    # Network accessibility by ward.
    # --------------------------------------------------

    result = (
        df.groupby("ward_id")
        .agg(
            analysis_stops_tested=(
                "analysis_stop_id",
                "nunique",
            ),
            transit_reachable=(
                "reachable_60m",
                lambda x: int(
                    (
                        x.astype(bool)
                    ).sum()
                ),
            ),
            reachable_30m=(
                "reachable_30m",
                "sum",
            ),
            reachable_45m=(
                "reachable_45m",
                "sum",
            ),
            reachable_60m=(
                "reachable_60m",
                "sum",
            ),
        )
        .reset_index()
    )

    # --------------------------------------------------
    # Percent of representative network reachable.
    # --------------------------------------------------

    result["network_pct_30m"] = (
        result["reachable_30m"]
        / result["analysis_stops_tested"]
        * 100
    )

    result["network_pct_45m"] = (
        result["reachable_45m"]
        / result["analysis_stops_tested"]
        * 100
    )

    result["network_pct_60m"] = (
        result["reachable_60m"]
        / result["analysis_stops_tested"]
        * 100
    )

    # --------------------------------------------------
    # Composite network accessibility indicator.
    #
    # Equal-weight average across the three thresholds.
    # --------------------------------------------------

    result["network_accessibility_score"] = (
        result["network_pct_30m"]
        + result["network_pct_45m"]
        + result["network_pct_60m"]
    ) / 3

    result = (
        result
        .sort_values(
            "network_accessibility_score",
            ascending=False,
        )
        .reset_index(drop=True)
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(
        OUTPUT,
        index=False,
    )

    print()
    print("=== WARD NETWORK ACCESSIBILITY ===")
    print(f"Wards: {len(result)}")

    print()
    print(
        result[
            [
                "ward_id",
                "network_pct_30m",
                "network_pct_45m",
                "network_pct_60m",
                "network_accessibility_score",
            ]
        ].to_string(index=False)
    )

    print()
    print(
        f"Saved: {OUTPUT}"
    )

    print(
        f"Outliers saved: {OUTLIERS}"
    )


if __name__ == "__main__":
    main()