from pathlib import Path

import pandas as pd


MATRIX_FILE = Path(
    "data/processed/routing/accessibility_matrix_full.csv"
)

DESTINATIONS_FILE = Path(
    "data/processed/destinations/final_destinations.csv"
)

STOPS_FILE = Path(
    "data/processed/routing/pune_stops_4123.csv"
)


matrix = pd.read_csv(MATRIX_FILE)
destinations = pd.read_csv(DESTINATIONS_FILE)
stops = pd.read_csv(STOPS_FILE)


# ------------------------------------------------------------
# Get the 9 problematic destinations
# ------------------------------------------------------------

error_ids = (
    matrix.loc[
        matrix["status"] == "ROUTING_ERROR",
        "destination_id",
    ]
    .unique()
)


error_destinations = destinations[
    destinations["destination_id"].isin(error_ids)
].copy()


print("\n=== ERROR DESTINATIONS ===")

print(
    error_destinations[
        [
            "destination_id",
            "name",
            "category",
            "subcategory",
            "latitude",
            "longitude",
        ]
    ]
    .to_string(index=False)
)


# ------------------------------------------------------------
# Find nearest OTP stop
# ------------------------------------------------------------

def nearest_stop(lat, lon):
    distances = (
        (stops["lat"] - lat) ** 2
        + (stops["lon"] - lon) ** 2
    )

    index = distances.idxmin()

    stop = stops.loc[index]

    # Rough degree → km approximation.
    # Good enough for diagnostic purposes.
    lat_km = (stop["lat"] - lat) * 111
    lon_km = (stop["lon"] - lon) * 111

    distance_km = (
        lat_km ** 2 + lon_km ** 2
    ) ** 0.5

    return (
        stop["gtfsId"],
        stop["name"],
        distance_km,
    )


results = []

for _, row in error_destinations.iterrows():

    gtfs_id, stop_name, distance_km = nearest_stop(
        row["latitude"],
        row["longitude"],
    )

    results.append(
        {
            "destination_id": row["destination_id"],
            "name": row["name"],
            "nearest_stop_id": gtfs_id,
            "nearest_stop_name": stop_name,
            "approx_distance_km": distance_km,
        }
    )


nearest = pd.DataFrame(results)


print("\n=== NEAREST OTP STOP ===")

print(
    nearest
    .sort_values("approx_distance_km")
    .to_string(index=False)
)