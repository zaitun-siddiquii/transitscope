from pathlib import Path

import pandas as pd


# ============================================================
# INPUTS
# ============================================================

ACCESSIBILITY_FILE = Path(
    "data/processed/analysis/ward_opportunity_accessibility.csv"
)

POPULATION_FILE = Path(
    "data/processed/population/worldpop_2025_pmc_wards.csv"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_population_accessibility.csv"
)


# ============================================================
# MAIN
# ============================================================

def main():

    print("Loading opportunity accessibility...")
    accessibility = pd.read_csv(
        ACCESSIBILITY_FILE
    )

    print("Loading WorldPop population...")
    population = pd.read_csv(
        POPULATION_FILE
    )

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if len(accessibility) != 58:
        raise ValueError(
            f"Expected 58 accessibility wards, "
            f"found {len(accessibility)}"
        )

    if len(population) != 58:
        raise ValueError(
            f"Expected 58 population wards, "
            f"found {len(population)}"
        )

    if accessibility["ward_id"].duplicated().any():
        raise ValueError(
            "Duplicate ward_id values in accessibility data."
        )

    if population["wardnum"].duplicated().any():
        raise ValueError(
            "Duplicate wardnum values in population data."
        )

    # --------------------------------------------------------
    # Normalize ward identifiers
    # --------------------------------------------------------

    accessibility["ward_id"] = (
        accessibility["ward_id"]
        .astype(str)
        .str.strip()
    )

    population["wardnum"] = (
        population["wardnum"]
        .astype(str)
        .str.strip()
    )

    # --------------------------------------------------------
    # Select population fields
    # --------------------------------------------------------

    population = population[
        [
            "wardnum",
            "Name1",
            "Name2",
            "sum",
        ]
    ].copy()

    population = population.rename(
        columns={
            "wardnum": "ward_id",
            "Name1": "ward_name",
            "Name2": "ward_area_name",
            "sum": "population_2025",
        }
    )

    # --------------------------------------------------------
    # Join
    # --------------------------------------------------------

    result = accessibility.merge(
        population,
        on="ward_id",
        how="left",
        validate="one_to_one",
    )

    # --------------------------------------------------------
    # Validate join
    # --------------------------------------------------------

    if result["population_2025"].isna().any():

        missing = result.loc[
            result["population_2025"].isna(),
            "ward_id",
        ].tolist()

        raise ValueError(
            f"Population missing for wards: {missing}"
        )

    if len(result) != 58:
        raise ValueError(
            f"Expected 58 joined wards, "
            f"found {len(result)}"
        )

    # --------------------------------------------------------
    # Population share
    #
    # Useful for population-weighted citywide statistics.
    # --------------------------------------------------------

    total_population = (
        result["population_2025"].sum()
    )

    result["population_share_pct"] = (
        result["population_2025"]
        / total_population
        * 100
    )

    # --------------------------------------------------------
    # Population-weighted accessibility contributions
    #
    # These are NOT "people inaccessible".
    # They are each ward's contribution to a citywide
    # population-weighted accessibility statistic.
    # --------------------------------------------------------

    for threshold in [30, 45, 60]:

        result[
            f"population_weighted_destination_access_{threshold}m"
        ] = (
            result[
                f"destination_pct_{threshold}m"
            ]
            * result["population_2025"]
            / total_population
        )

        result[
            f"population_weighted_healthcare_access_{threshold}m"
        ] = (
            result[
                f"healthcare_pct_{threshold}m"
            ]
            * result["population_2025"]
            / total_population
        )

        result[
            f"population_weighted_education_access_{threshold}m"
        ] = (
            result[
                f"education_pct_{threshold}m"
            ]
            * result["population_2025"]
            / total_population
        )

    # --------------------------------------------------------
    # Sort by ward
    # --------------------------------------------------------

    result = result.sort_values(
        "ward_id",
        key=lambda s: s.astype(int),
    ).reset_index(drop=True)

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
    print("=== POPULATION + ACCESSIBILITY ===")
    print(f"Wards: {len(result)}")
    print(
        f"Total modeled population: "
        f"{total_population:,.0f}"
    )

    print()
    print(
        result[
            [
                "ward_id",
                "ward_name",
                "population_2025",
                "destination_pct_45m",
                "healthcare_pct_45m",
                "education_pct_45m",
            ]
        ].to_string(index=False)
    )

    print()
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()