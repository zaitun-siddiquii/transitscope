from pathlib import Path

import geopandas as gpd
import pandas as pd


ROUTING_FILE = Path(
    "data/processed/routing/cleaned_ward_stop_accessibility.csv"
)

POPULATION_FILE = Path(
    "data/processed/population/worldpop_2025_pmc_wards.gpkg"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_network_accessibility_final.csv"
)


def main() -> None:

    print("Loading routing matrix...")
    routing = pd.read_csv(ROUTING_FILE)

    print("Loading population...")
    population = gpd.read_file(
        POPULATION_FILE,
        layer="stats",
    )

    # ---------------------------------------------------------
    # Normalize IDs.
    # ---------------------------------------------------------

    routing["ward_id"] = (
        routing["ward_id"]
        .astype(str)
        .str.strip()
    )

    population["ward_id"] = (
        population["wardnum"]
        .astype(str)
        .str.strip()
    )

    population["population_2025"] = pd.to_numeric(
        population["sum"],
        errors="coerce",
    )

    # ---------------------------------------------------------
    # Routing validity.
    #
    # REQUEST_FAILED is unknown, not unreachable.
    # ---------------------------------------------------------

    routing["evaluated"] = (
        routing["clean_status"]
        != "REQUEST_FAILED"
    )

    # ---------------------------------------------------------
    # Aggregate each ward.
    # ---------------------------------------------------------

    rows = []

    for ward_id, group in routing.groupby(
        "ward_id",
        sort=True,
    ):

        evaluated = group[
            group["evaluated"]
        ].copy()

        denominator = len(evaluated)

        reachable_30 = int(
            evaluated["reachable_30m"].sum()
        )

        reachable_45 = int(
            evaluated["reachable_45m"].sum()
        )

        reachable_60 = int(
            evaluated["reachable_60m"].sum()
        )

        rows.append(
            {
                "ward_id": ward_id,
                "analysis_stops": denominator,
                "reachable_30m": reachable_30,
                "reachable_45m": reachable_45,
                "reachable_60m": reachable_60,
                "network_pct_30m": (
                    reachable_30
                    / denominator
                    * 100
                ),
                "network_pct_45m": (
                    reachable_45
                    / denominator
                    * 100
                ),
                "network_pct_60m": (
                    reachable_60
                    / denominator
                    * 100
                ),
            }
        )

    result = pd.DataFrame(rows)

    # ---------------------------------------------------------
    # Merge population.
    # ---------------------------------------------------------

    population = population[
        [
            "ward_id",
            "population_2025",
        ]
    ].copy()

    result = result.merge(
        population,
        on="ward_id",
        how="left",
        validate="one_to_one",
    )

    if len(result) != 58:
        raise ValueError(
            f"Expected 58 wards, got {len(result)}"
        )

    if result["population_2025"].isna().any():
        missing = result.loc[
            result["population_2025"].isna(),
            "ward_id",
        ].tolist()

        raise ValueError(
            f"Missing population for wards: {missing}"
        )

    # ---------------------------------------------------------
    # Composite network accessibility score.
    #
    # Equal-weighted across 30/45/60 minutes.
    # This is our NETWORK score, not final opportunity score.
    # ---------------------------------------------------------

    result[
        "network_accessibility_score"
    ] = (
        result["network_pct_30m"]
        + result["network_pct_45m"]
        + result["network_pct_60m"]
    ) / 3

    # ---------------------------------------------------------
    # Deficit relative to 100% network accessibility.
    # ---------------------------------------------------------

    result[
        "network_deficit_45m"
    ] = (
        100
        - result["network_pct_45m"]
    )

    result[
        "population_exposed_45m"
    ] = (
        result["population_2025"]
        * result["network_deficit_45m"]
        / 100
    )

    # ---------------------------------------------------------
    # Rank wards.
    # ---------------------------------------------------------

    result[
        "accessibility_rank"
    ] = (
        result[
            "network_accessibility_score"
        ]
        .rank(
            method="min",
            ascending=False,
        )
        .astype(int)
    )

    result = result.sort_values(
        "accessibility_rank"
    ).reset_index(
        drop=True
    )

    # ---------------------------------------------------------
    # Save.
    # ---------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    # ---------------------------------------------------------
    # Report.
    # ---------------------------------------------------------

    print()
    print("=== TRANSITSCOPE NETWORK ACCESSIBILITY ===")
    print(f"Wards: {len(result)}")
    print(
        "Population: "
        f"{result['population_2025'].sum():,.0f}"
    )

    print()
    print("Top 10 wards:")
    print(
        result[
            [
                "accessibility_rank",
                "ward_id",
                "population_2025",
                "network_pct_30m",
                "network_pct_45m",
                "network_pct_60m",
                "network_accessibility_score",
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
                "accessibility_rank",
                "ward_id",
                "population_2025",
                "network_pct_30m",
                "network_pct_45m",
                "network_pct_60m",
                "network_accessibility_score",
            ]
        ]
        .tail(10)
        .sort_values(
            "network_accessibility_score"
        )
        .to_string(index=False)
    )

    print()
    print(
        "Top 10 wards by population exposed "
        "to 45-minute network deficit:"
    )

    print(
        result[
            [
                "ward_id",
                "population_2025",
                "network_pct_45m",
                "population_exposed_45m",
            ]
        ]
        .sort_values(
            "population_exposed_45m",
            ascending=False,
        )
        .head(10)
        .to_string(index=False)
    )

    print()
    print(
        f"Saved: {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()