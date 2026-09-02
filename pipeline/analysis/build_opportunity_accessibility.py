from pathlib import Path

import pandas as pd


# ============================================================
# INPUT / OUTPUT
# ============================================================

INPUT_FILE = Path(
    "data/processed/routing/accessibility_matrix_full.csv"
)

DESTINATIONS_FILE = Path(
    "data/processed/destinations/final_destinations.csv"
)

OUTPUT_FILE = Path(
    "data/processed/analysis/ward_opportunity_accessibility.csv"
)


# ============================================================
# MAIN
# ============================================================

def main():

    print("Loading completed routing matrix...")
    routing = pd.read_csv(INPUT_FILE)

    print("Loading destination universe...")
    destinations = pd.read_csv(DESTINATIONS_FILE)

    # --------------------------------------------------------
    # Basic structural checks
    # --------------------------------------------------------

    if len(routing) != 108402:
        raise ValueError(
            f"Expected 108402 routing rows, found {len(routing)}"
        )

    if len(destinations) != 1869:
        raise ValueError(
            f"Expected 1869 destinations, found {len(destinations)}"
        )

    if routing[
        ["ward_id", "destination_id"]
    ].duplicated().any():
        raise ValueError(
            "Duplicate ward/destination pairs found."
        )

    # --------------------------------------------------------
    # Normalize IDs
    # --------------------------------------------------------

    routing["ward_id"] = (
        routing["ward_id"]
        .astype(str)
        .str.strip()
    )

    routing["destination_id"] = (
        routing["destination_id"]
        .astype(str)
        .str.strip()
    )

    destinations["destination_id"] = (
        destinations["destination_id"]
        .astype(str)
        .str.strip()
    )

    # --------------------------------------------------------
    # Travel time
    # --------------------------------------------------------

    routing["duration_minutes"] = (
        pd.to_numeric(
            routing["duration_seconds"],
            errors="coerce",
        )
        / 60.0
    )

    # Only successful transit itineraries have a usable
    # travel time.
    routing["is_transit_reachable"] = (
        routing["status"] == "OK"
    )

    # --------------------------------------------------------
    # Join destination category.
    #
    # This is deliberately taken from the authoritative
    # destination universe rather than relying on the matrix.
    # --------------------------------------------------------

    routing = routing.merge(
        destinations[
            [
                "destination_id",
                "category",
                "subcategory",
            ]
        ],
        on="destination_id",
        how="left",
        suffixes=("", "_destination"),
    )

    # --------------------------------------------------------
    # Thresholds
    # --------------------------------------------------------

    for threshold in [30, 45, 60]:

        routing[
            f"reachable_{threshold}m"
        ] = (
            routing["is_transit_reachable"]
            & (
                routing["duration_minutes"]
                <= threshold
            )
        )

    # --------------------------------------------------------
    # Aggregate wards
    # --------------------------------------------------------

    rows = []

    for ward_id, group in routing.groupby(
        "ward_id",
        sort=True,
    ):

        healthcare = group[
            group["category"] == "healthcare"
        ]

        education = group[
            group["category"] == "education"
        ]

        row = {
            "ward_id": ward_id,
            "total_destinations": len(group),

            "routing_ok": int(
                (group["status"] == "OK").sum()
            ),

            "no_transit_itinerary": int(
                (
                    group["status"]
                    == "NO_TRANSIT_ITINERARY"
                ).sum()
            ),

            "routing_error": int(
                (
                    group["status"]
                    == "ROUTING_ERROR"
                ).sum()
            ),
        }

        for threshold in [30, 45, 60]:

            row[
                f"destinations_{threshold}m"
            ] = int(
                group[
                    f"reachable_{threshold}m"
                ].sum()
            )

            row[
                f"healthcare_{threshold}m"
            ] = int(
                healthcare[
                    f"reachable_{threshold}m"
                ].sum()
            )

            row[
                f"education_{threshold}m"
            ] = int(
                education[
                    f"reachable_{threshold}m"
                ].sum()
            )

        rows.append(row)

    result = pd.DataFrame(rows)

    # --------------------------------------------------------
    # Percentages
    # --------------------------------------------------------

    healthcare_total = (
        destinations["category"]
        .eq("healthcare")
        .sum()
    )

    education_total = (
        destinations["category"]
        .eq("education")
        .sum()
    )

    for threshold in [30, 45, 60]:

        result[
            f"destination_pct_{threshold}m"
        ] = (
            result[
                f"destinations_{threshold}m"
            ]
            / len(destinations)
            * 100
        )

        result[
            f"healthcare_pct_{threshold}m"
        ] = (
            result[
                f"healthcare_{threshold}m"
            ]
            / healthcare_total
            * 100
        )

        result[
            f"education_pct_{threshold}m"
        ] = (
            result[
                f"education_{threshold}m"
            ]
            / education_total
            * 100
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

    print()
    print("=== OPPORTUNITY ACCESSIBILITY ===")
    print(f"Wards: {len(result)}")
    print(f"Destinations: {len(destinations)}")
    print(f"Healthcare: {healthcare_total}")
    print(f"Education: {education_total}")

    print()
    print(
        result[
            [
                "ward_id",
                "destinations_45m",
                "healthcare_45m",
                "education_45m",
                "destination_pct_45m",
                "healthcare_pct_45m",
                "education_pct_45m",
            ]
        ]
        .sort_values(
            "destination_pct_45m",
            ascending=False,
        )
        .to_string(index=False)
    )

    print()
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()