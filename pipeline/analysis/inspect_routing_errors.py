from pathlib import Path

import pandas as pd


MATRIX_FILE = Path(
    "data/processed/routing/accessibility_matrix_full.csv"
)

DESTINATIONS_FILE = Path(
    "data/processed/destinations/final_destinations.csv"
)


matrix = pd.read_csv(MATRIX_FILE)
destinations = pd.read_csv(DESTINATIONS_FILE)


# Routing errors only
errors = matrix[
    matrix["status"] == "ROUTING_ERROR"
].copy()


print("\n=== ROUTING ERROR SUMMARY ===")
print("Total routing errors:", len(errors))
print("Unique wards:", errors["ward_id"].nunique())
print("Unique destinations:", errors["destination_id"].nunique())


# Which destinations cause errors?
error_destinations = (
    errors["destination_id"]
    .value_counts()
    .rename("error_count")
    .reset_index()
)

error_destinations.columns = [
    "destination_id",
    "error_count",
]


# Add destination metadata
error_destinations = error_destinations.merge(
    destinations[
        [
            "destination_id",
            "name",
            "category",
            "subcategory",
        ]
    ],
    on="destination_id",
    how="left",
)


print("\n=== DESTINATIONS CAUSING ROUTING ERRORS ===")

print(
    error_destinations
    .sort_values("error_count", ascending=False)
    .to_string(index=False)
)


# Category summary
print("\n=== ERROR COUNT BY CATEGORY ===")

print(
    error_destinations
    .groupby("category")["error_count"]
    .sum()
    .sort_values(ascending=False)
    .to_string()
)