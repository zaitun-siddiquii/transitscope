from pathlib import Path

import pandas as pd


# ============================================================
# INPUT / OUTPUT
# ============================================================

INPUT_FILE = Path(
    "data/processed/analysis/ward_population_accessibility.csv"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_priority_analysis.csv"
)


# ============================================================
# SETTINGS
# ============================================================

PRIMARY_THRESHOLD = 45


# ============================================================
# MAIN
# ============================================================

def main():

    print("Loading population + accessibility data...")

    df = pd.read_csv(INPUT_FILE)

    # --------------------------------------------------------
    # Basic check
    # --------------------------------------------------------

    if len(df) != 58:
        raise ValueError(
            f"Expected 58 wards, found {len(df)}"
        )

    # --------------------------------------------------------
    # Population benchmarks
    # --------------------------------------------------------

    population_q3 = df["population_2025"].quantile(0.75)

    # --------------------------------------------------------
    # Accessibility benchmarks
    #
    # Q1 = bottom 25% of wards
    # --------------------------------------------------------

    destination_q1 = df[
        "destination_pct_45m"
    ].quantile(0.25)

    healthcare_q1 = df[
        "healthcare_pct_45m"
    ].quantile(0.25)

    education_q1 = df[
        "education_pct_45m"
    ].quantile(0.25)

    # --------------------------------------------------------
    # Population percentile
    # --------------------------------------------------------

    df["population_percentile"] = (
        df["population_2025"]
        .rank(
            pct=True,
            method="average",
        )
        * 100
    )

    # --------------------------------------------------------
    # Accessibility percentiles
    #
    # Higher percentile = better accessibility
    # --------------------------------------------------------

    df["destination_access_percentile"] = (
        df["destination_pct_45m"]
        .rank(
            pct=True,
            method="average",
        )
        * 100
    )

    df["healthcare_access_percentile"] = (
        df["healthcare_pct_45m"]
        .rank(
            pct=True,
            method="average",
        )
        * 100
    )

    df["education_access_percentile"] = (
        df["education_pct_45m"]
        .rank(
            pct=True,
            method="average",
        )
        * 100
    )

    # --------------------------------------------------------
    # Citywide population-weighted benchmarks
    # --------------------------------------------------------

    total_population = df[
        "population_2025"
    ].sum()

    destination_benchmark = (
        (
            df["destination_pct_45m"]
            * df["population_2025"]
        ).sum()
        / total_population
    )

    healthcare_benchmark = (
        (
            df["healthcare_pct_45m"]
            * df["population_2025"]
        ).sum()
        / total_population
    )

    education_benchmark = (
        (
            df["education_pct_45m"]
            * df["population_2025"]
        ).sum()
        / total_population
    )

    # --------------------------------------------------------
    # Accessibility gaps
    #
    # Positive = below the citywide weighted benchmark
    # --------------------------------------------------------

    df["destination_gap_45m"] = (
        destination_benchmark
        - df["destination_pct_45m"]
    )

    df["healthcare_gap_45m"] = (
        healthcare_benchmark
        - df["healthcare_pct_45m"]
    )

    df["education_gap_45m"] = (
        education_benchmark
        - df["education_pct_45m"]
    )

    # --------------------------------------------------------
    # Priority classification
    #
    # Priority 1:
    #   Bottom quartile accessibility
    #   AND top quartile population
    #
    # Priority 2:
    #   Bottom quartile accessibility
    #   but not top quartile population
    #
    # Priority 3:
    #   Top quartile population
    #   but not bottom quartile accessibility
    #
    # Monitor:
    #   Everything else
    # --------------------------------------------------------

    def classify_priority(
        accessibility_column,
        accessibility_q1,
    ):

        low_access = (
            df[accessibility_column]
            <= accessibility_q1
        )

        high_population = (
            df["population_2025"]
            >= population_q3
        )

        result = pd.Series(
            "Monitor",
            index=df.index,
        )

        result.loc[
            low_access & ~high_population
        ] = "Priority 2"

        result.loc[
            ~low_access & high_population
        ] = "Priority 3"

        result.loc[
            low_access & high_population
        ] = "Priority 1"

        return result

    df["overall_priority"] = classify_priority(
        "destination_pct_45m",
        destination_q1,
    )

    df["healthcare_priority"] = classify_priority(
        "healthcare_pct_45m",
        healthcare_q1,
    )

    df["education_priority"] = classify_priority(
        "education_pct_45m",
        education_q1,
    )

    # --------------------------------------------------------
    # Keep useful columns
    # --------------------------------------------------------

    columns = [
        "ward_id",
        "ward_name",
        "ward_area_name",
        "population_2025",
        "population_share_pct",

        # Accessibility
        "destination_pct_30m",
        "destination_pct_45m",
        "destination_pct_60m",

        "healthcare_pct_30m",
        "healthcare_pct_45m",
        "healthcare_pct_60m",

        "education_pct_30m",
        "education_pct_45m",
        "education_pct_60m",

        # Percentiles
        "population_percentile",
        "destination_access_percentile",
        "healthcare_access_percentile",
        "education_access_percentile",

        # Gaps
        "destination_gap_45m",
        "healthcare_gap_45m",
        "education_gap_45m",

        # Priority
        "overall_priority",
        "healthcare_priority",
        "education_priority",
    ]

    result = df[columns].copy()

    # --------------------------------------------------------
    # Sort
    # --------------------------------------------------------

    result = result.sort_values(
        [
            "overall_priority",
            "destination_pct_45m",
        ],
        ascending=[
            True,
            True,
        ],
    )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    # --------------------------------------------------------
    # Report
    # --------------------------------------------------------

    print()
    print("=== PRIORITY ANALYSIS ===")

    print(
        f"Population Q3: "
        f"{population_q3:,.2f}"
    )

    print(
        f"Destination accessibility Q1: "
        f"{destination_q1:.3f}%"
    )

    print(
        f"Healthcare accessibility Q1: "
        f"{healthcare_q1:.3f}%"
    )

    print(
        f"Education accessibility Q1: "
        f"{education_q1:.3f}%"
    )

    print()
    print("Population-weighted 45-min benchmarks:")

    print(
        f"Destination: "
        f"{destination_benchmark:.3f}%"
    )

    print(
        f"Healthcare: "
        f"{healthcare_benchmark:.3f}%"
    )

    print(
        f"Education: "
        f"{education_benchmark:.3f}%"
    )

    print()
    print("Overall priority counts:")

    print(
        result["overall_priority"]
        .value_counts()
        .to_string()
    )

    print()
    print("Healthcare priority counts:")

    print(
        result["healthcare_priority"]
        .value_counts()
        .to_string()
    )

    print()
    print("Education priority counts:")

    print(
        result["education_priority"]
        .value_counts()
        .to_string()
    )

    print()
    print("=== TOP OVERALL PRIORITY WARDS ===")

    print(
        result[
            [
                "ward_id",
                "ward_name",
                "population_2025",
                "destination_pct_45m",
                "healthcare_pct_45m",
                "education_pct_45m",
                "overall_priority",
            ]
        ]
        .sort_values(
            [
                "overall_priority",
                "destination_pct_45m",
            ],
            ascending=[
                True,
                True,
            ],
        )
        .head(15)
        .to_string(index=False)
    )

    print()
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()