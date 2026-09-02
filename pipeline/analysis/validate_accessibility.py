from pathlib import Path

import pandas as pd


ACCESS_FILE = Path(
    "data/processed/analysis/ward_opportunity_accessibility.csv"
)

POP_FILE = Path(
    "data/processed/analysis/ward_population_accessibility.csv"
)


def summary(df, columns):
    return (
        df[columns]
        .describe()
        .T[
            ["min", "25%", "50%", "mean", "75%", "max"]
        ]
        .rename(
            columns={
                "25%": "q1",
                "50%": "median",
                "75%": "q3",
            }
        )
        .round(3)
    )


access = pd.read_csv(ACCESS_FILE)
pop = pd.read_csv(POP_FILE)


# ============================================================
# 1. BASIC CHECKS
# ============================================================

print("\n=== BASIC CHECKS ===")

print("Accessibility rows:", len(access))
print("Population rows:", len(pop))
print("Duplicate accessibility wards:",
      access["ward_id"].duplicated().sum())
print("Duplicate population wards:",
      pop["ward_id"].duplicated().sum())
print(
    "Ward IDs match:",
    set(access["ward_id"]) == set(pop["ward_id"])
)
print(
    "Missing values in accessibility:",
    access.isna().sum().sum()
)
print(
    "Missing values in population file:",
    pop.isna().sum().sum()
)


# ============================================================
# 2. ACCESSIBILITY DISTRIBUTIONS
# ============================================================

print("\n=== DESTINATION ACCESSIBILITY ===")

print(
    summary(
        access,
        [
            "destination_pct_30m",
            "destination_pct_45m",
            "destination_pct_60m",
        ],
    )
)


print("\n=== HEALTHCARE ACCESSIBILITY ===")

print(
    summary(
        access,
        [
            "healthcare_pct_30m",
            "healthcare_pct_45m",
            "healthcare_pct_60m",
        ],
    )
)


print("\n=== EDUCATION ACCESSIBILITY ===")

print(
    summary(
        access,
        [
            "education_pct_30m",
            "education_pct_45m",
            "education_pct_60m",
        ],
    )
)


# ============================================================
# 3. MONOTONICITY
# ============================================================

print("\n=== MONOTONICITY ===")

for category in [
    "destination",
    "healthcare",
    "education",
]:

    c30 = f"{category}_pct_30m"
    c45 = f"{category}_pct_45m"
    c60 = f"{category}_pct_60m"

    print(
        category,
        "30>45:",
        (access[c30] > access[c45]).sum(),
        "| 45>60:",
        (access[c45] > access[c60]).sum(),
    )


# ============================================================
# 4. COUNT → PERCENTAGE CHECK
# ============================================================

print("\n=== COUNT → PERCENTAGE CHECK ===")

checks = [
    ("destinations", "destination", 1869),
    ("healthcare", "healthcare", 1271),
    ("education", "education", 598),
]

for count_prefix, pct_prefix, denominator in checks:

    for t in [30, 45, 60]:

        count_col = f"{count_prefix}_{t}m"
        pct_col = f"{pct_prefix}_pct_{t}m"

        expected = (
            access[count_col]
            / denominator
            * 100
        )

        difference = (
            access[pct_col] - expected
        ).abs()

        print(
            f"{count_prefix} {t}m:",
            "violations =",
            (difference > 1e-9).sum(),
            "| max difference =",
            difference.max(),
        )


# ============================================================
# 5. POPULATION-WEIGHTED CITYWIDE ACCESSIBILITY
# ============================================================

print("\n=== POPULATION-WEIGHTED ACCESSIBILITY ===")

total_population = pop["population_2025"].sum()

print(
    "Total modeled population:",
    f"{total_population:,.2f}"
)

for category in [
    "destination",
    "healthcare",
    "education",
]:

    for t in [30, 45, 60]:

        col = f"{category}_pct_{t}m"

        weighted = (
            (
                pop[col]
                * pop["population_2025"]
            ).sum()
            / total_population
        )

        unweighted = pop[col].mean()

        print(
            f"{category} {t}m:",
            f"weighted={weighted:.3f}%",
            f"| unweighted={unweighted:.3f}%",
        )


# ============================================================
# 6. EXTREMES + POPULATION
# ============================================================

print("\n=== BOTTOM 10 — 45 MIN DESTINATION ACCESS ===")

print(
    pop[
        [
            "ward_id",
            "ward_name",
            "population_2025",
            "destination_pct_45m",
            "healthcare_pct_45m",
            "education_pct_45m",
        ]
    ]
    .sort_values("destination_pct_45m")
    .head(10)
    .to_string(index=False)
)


print("\n=== TOP 10 — 45 MIN DESTINATION ACCESS ===")

print(
    pop[
        [
            "ward_id",
            "ward_name",
            "population_2025",
            "destination_pct_45m",
            "healthcare_pct_45m",
            "education_pct_45m",
        ]
    ]
    .sort_values(
        "destination_pct_45m",
        ascending=False,
    )
    .head(10)
    .to_string(index=False)
)


print("\n=== HIGH POPULATION + LOW ACCESS ===")

print(
    pop[
        [
            "ward_id",
            "ward_name",
            "population_2025",
            "destination_pct_45m",
            "healthcare_pct_45m",
            "education_pct_45m",
        ]
    ]
    .sort_values(
        [
            "destination_pct_45m",
            "population_2025",
        ],
        ascending=[
            True,
            False,
        ],
    )
    .head(15)
    .to_string(index=False)
)


# ============================================================
# 7. ROUTING QUALITY
# ============================================================

print("\n=== ROUTING QUALITY ===")

print(
    access[
        [
            "routing_ok",
            "no_transit_itinerary",
            "routing_error",
        ]
    ].sum()
)

quality = access[
    [
        "ward_id",
        "routing_ok",
        "no_transit_itinerary",
        "routing_error",
    ]
].copy()

quality["total"] = (
    quality["routing_ok"]
    + quality["no_transit_itinerary"]
    + quality["routing_error"]
)

quality["routing_error_pct"] = (
    quality["routing_error"]
    / quality["total"]
    * 100
)

quality["no_transit_pct"] = (
    quality["no_transit_itinerary"]
    / quality["total"]
    * 100
)

print("\nHighest routing-error wards:")

print(
    quality
    .sort_values(
        "routing_error_pct",
        ascending=False,
    )
    .head(10)
    .to_string(index=False)
)

print("\nHighest NO_TRANSIT_ITINERARY wards:")

print(
    quality
    .sort_values(
        "no_transit_pct",
        ascending=False,
    )
    .head(10)
    .to_string(index=False)
)


print("\n=== VALIDATION COMPLETE ===")