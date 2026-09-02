from pathlib import Path

import pandas as pd


INPUT = Path(
    "data/processed/routing/accessibility_matrix_50.csv"
)

OUTPUT = Path(
    "data/processed/routing/ward_accessibility_50.csv"
)


def main():
    df = pd.read_csv(INPUT)

    print(f"Input rows: {len(df)}")

    # Only successful transit itineraries.
    ok = df[df["status"] == "OK"].copy()

    if ok.empty:
        raise RuntimeError("No successful transit itineraries found.")

    ok["duration_seconds"] = pd.to_numeric(
        ok["duration_seconds"],
        errors="coerce",
    )

    ok["duration_minutes"] = (
        ok["duration_seconds"] / 60.0
    )

    # --------------------------------------------------------
    # Threshold flags
    # --------------------------------------------------------

    ok["reachable_30m"] = (
        ok["duration_minutes"] <= 30
    )

    ok["reachable_45m"] = (
        ok["duration_minutes"] <= 45
    )

    ok["reachable_60m"] = (
        ok["duration_minutes"] <= 60
    )

    # --------------------------------------------------------
    # Aggregate total destinations
    # --------------------------------------------------------

    total = ok.groupby("ward_id").agg(
        destinations_30m=(
            "reachable_30m",
            "sum",
        ),
        destinations_45m=(
            "reachable_45m",
            "sum",
        ),
        destinations_60m=(
            "reachable_60m",
            "sum",
        ),
        successful_routes=(
            "destination_id",
            "count",
        ),
    )

    # --------------------------------------------------------
    # Healthcare
    # --------------------------------------------------------

    healthcare = ok[
        ok["category"] == "healthcare"
    ].groupby("ward_id").agg(
        healthcare_30m=(
            "reachable_30m",
            "sum",
        ),
        healthcare_45m=(
            "reachable_45m",
            "sum",
        ),
        healthcare_60m=(
            "reachable_60m",
            "sum",
        ),
    )

    # --------------------------------------------------------
    # Education
    # --------------------------------------------------------

    education = ok[
        ok["category"] == "education"
    ].groupby("ward_id").agg(
        education_30m=(
            "reachable_30m",
            "sum",
        ),
        education_45m=(
            "reachable_45m",
            "sum",
        ),
        education_60m=(
            "reachable_60m",
            "sum",
        ),
    )

    # --------------------------------------------------------
    # Join all results
    # --------------------------------------------------------

    result = total.join(
        healthcare,
        how="left",
    ).join(
        education,
        how="left",
    )

    result = result.fillna(0)

    result = result.reset_index()

    # --------------------------------------------------------
    # Percentages
    #
    # 50 destinations total in the analysis sample.
    # Category denominators are calculated from the sample.
    # --------------------------------------------------------

    healthcare_total = (
        ok[ok["category"] == "healthcare"]
        ["destination_id"]
        .nunique()
    )

    education_total = (
        ok[ok["category"] == "education"]
        ["destination_id"]
        .nunique()
    )

    if healthcare_total > 0:
        result["healthcare_pct_30m"] = (
            result["healthcare_30m"]
            / healthcare_total
            * 100
        )

        result["healthcare_pct_45m"] = (
            result["healthcare_45m"]
            / healthcare_total
            * 100
        )

        result["healthcare_pct_60m"] = (
            result["healthcare_60m"]
            / healthcare_total
            * 100
        )
    else:
        result[
            [
                "healthcare_pct_30m",
                "healthcare_pct_45m",
                "healthcare_pct_60m",
            ]
        ] = 0

    if education_total > 0:
        result["education_pct_30m"] = (
            result["education_30m"]
            / education_total
            * 100
        )

        result["education_pct_45m"] = (
            result["education_45m"]
            / education_total
            * 100
        )

        result["education_pct_60m"] = (
            result["education_60m"]
            / education_total
            * 100
        )
    else:
        result[
            [
                "education_pct_30m",
                "education_pct_45m",
                "education_pct_60m",
            ]
        ] = 0

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(
        OUTPUT,
        index=False,
    )

    print()
    print("=== WARD ACCESSIBILITY ===")
    print(f"Wards: {len(result)}")
    print(
        f"Healthcare destinations in sample: "
        f"{healthcare_total}"
    )
    print(
        f"Education destinations in sample: "
        f"{education_total}"
    )

    print()
    print(
        result[
            [
                "ward_id",
                "destinations_30m",
                "destinations_45m",
                "destinations_60m",
                "healthcare_30m",
                "healthcare_45m",
                "healthcare_60m",
                "education_30m",
                "education_45m",
                "education_60m",
            ]
        ]
        .sort_values("ward_id")
        .to_string(index=False)
    )

    print()
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
