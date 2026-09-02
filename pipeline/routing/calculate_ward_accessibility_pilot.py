from pathlib import Path

import geopandas as gpd
import pandas as pd


ACCESS_FILE = Path(
    "data/processed/routing/ward_accessibility_50.csv"
)

POP_FILE = Path(
    "data/processed/population/worldpop_2025_pmc_wards.gpkg"
)

OUTPUT = Path(
    "data/processed/routing/ward_accessibility_pilot.csv"
)


def main():

    # --------------------------------------------------------
    # Load accessibility results
    # --------------------------------------------------------

    access = pd.read_csv(ACCESS_FILE)

    # Force ward_id to the same string type on both sides.
    access["ward_id"] = (
        access["ward_id"]
        .astype(str)
        .str.strip()
    )

    print(f"Accessibility rows: {len(access)}")

    # --------------------------------------------------------
    # Load WorldPop ward population
    # --------------------------------------------------------

    population = gpd.read_file(
        POP_FILE,
        layer="stats",
    )

    population = population[
        ["wardnum", "sum"]
    ].copy()

    population["ward_id"] = (
        population["wardnum"]
        .astype(str)
        .str.strip()
    )

    population["population_2025"] = pd.to_numeric(
        population["sum"],
        errors="coerce",
    )

    population = population[
        [
            "ward_id",
            "population_2025",
        ]
    ]

    print(f"Population rows: {len(population)}")

    # --------------------------------------------------------
    # Validate population table
    # --------------------------------------------------------

    if len(population) != 58:
        raise ValueError(
            f"Expected 58 population rows, "
            f"found {len(population)}"
        )

    if population["ward_id"].duplicated().any():
        raise ValueError(
            "Duplicate ward IDs found in population table."
        )

    if population["population_2025"].isna().any():
        raise ValueError(
            "NULL population values found."
        )

    # --------------------------------------------------------
    # Merge
    # --------------------------------------------------------

    result = access.merge(
        population,
        on="ward_id",
        how="left",
        validate="one_to_one",
    )

    if len(result) != 58:
        raise ValueError(
            f"Expected 58 merged wards, "
            f"found {len(result)}"
        )

    if result["population_2025"].isna().any():
        missing = result.loc[
            result["population_2025"].isna(),
            "ward_id",
        ].tolist()

        raise ValueError(
            f"Missing population for wards: {missing}"
        )

    # --------------------------------------------------------
    # Pilot sample denominators
    # --------------------------------------------------------

    total_destinations = 50
    healthcare_destinations = 34
    education_destinations = 16

    # --------------------------------------------------------
    # Percent accessibility
    # --------------------------------------------------------

    for threshold in [30, 45, 60]:

        result[
            f"destination_pct_{threshold}m"
        ] = (
            result[
                f"destinations_{threshold}m"
            ]
            / total_destinations
            * 100
        )

        result[
            f"healthcare_pct_{threshold}m"
        ] = (
            result[
                f"healthcare_{threshold}m"
            ]
            / healthcare_destinations
            * 100
        )

        result[
            f"education_pct_{threshold}m"
        ] = (
            result[
                f"education_{threshold}m"
            ]
            / education_destinations
            * 100
        )

    # --------------------------------------------------------
    # Simple pilot deficit indicator
    # --------------------------------------------------------

    for threshold in [30, 45, 60]:

        result[
            f"accessibility_deficit_{threshold}m"
        ] = (
            100
            - result[
                f"destination_pct_{threshold}m"
            ]
        )

        result[
            f"population_exposure_{threshold}m"
        ] = (
            result["population_2025"]
            * result[
                f"accessibility_deficit_{threshold}m"
            ]
            / 100
        )

    # --------------------------------------------------------
    # Pilot composite score
    # --------------------------------------------------------

    result["pilot_accessibility_score"] = (
        result["destination_pct_30m"]
        + result["destination_pct_45m"]
        + result["destination_pct_60m"]
    ) / 3

    result = (
        result
        .sort_values(
            "pilot_accessibility_score",
            ascending=False,
        )
        .reset_index(drop=True)
    )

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

    # --------------------------------------------------------
    # Report
    # --------------------------------------------------------

    print()
    print("=== TRANSITSCOPE PILOT ACCESSIBILITY ===")
    print(f"Wards: {len(result)}")
    print(
        "WorldPop population: "
        f"{result['population_2025'].sum():,.0f}"
    )

    print()
    print("Top 10 wards:")
    print(
        result[
            [
                "ward_id",
                "population_2025",
                "destination_pct_30m",
                "destination_pct_45m",
                "destination_pct_60m",
                "pilot_accessibility_score",
            ]
        ]
        .head(10)
        .to_string(index=False)
    )

    print()
    print("Bottom 10 wards:")
    print(
        result[
            [
                "ward_id",
                "population_2025",
                "destination_pct_30m",
                "destination_pct_45m",
                "destination_pct_60m",
                "pilot_accessibility_score",
            ]
        ]
        .tail(10)
        .sort_values(
            "pilot_accessibility_score"
        )
        .to_string(index=False)
    )

    print()
    print("Highest population-exposure wards at 45 min:")
    print(
        result[
            [
                "ward_id",
                "population_2025",
                "population_exposure_45m",
                "destination_pct_45m",
            ]
        ]
        .sort_values(
            "population_exposure_45m",
            ascending=False,
        )
        .head(10)
        .to_string(index=False)
    )

    print()
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
