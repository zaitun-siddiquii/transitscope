from pathlib import Path
import geopandas as gpd

from pipeline.routing.otp_client import OTPClient


ORIGINS = Path(
    "data/processed/population/ward_origins.geojson"
)

DESTINATIONS = {
    "Pune Station": (18.5286, 73.8743),
    "Shivajinagar": (18.5308, 73.8470),
    "Swargate": (18.5018, 73.8636),
    "Hadapsar": (18.5089, 73.9260),
    "Katraj": (18.4529, 73.8666),
}


def main():
    wards = gpd.read_file(ORIGINS)

    ward = wards[wards["ward_id"] == "1"].iloc[0]

    origin = ward.geometry

    client = OTPClient()

    for name, (lat, lon) in DESTINATIONS.items():
        print(f"\n--- Ward 1 ? {name} ---")

        results = client.plan(
            origin_lat=origin.y,
            origin_lon=origin.x,
            destination_lat=lat,
            destination_lon=lon,
            departure_time="2026-08-28T08:00:00+05:30",
            itineraries=3,
        )

        if not results:
            print("No itinerary returned.")
            continue

        for i, result in enumerate(results, 1):
            print(
                f"{i}. "
                f"{result.duration_seconds / 60:.1f} min | "
                f"transfers={result.transfers} | "
                f"walk={result.walk_distance_m:.0f} m | "
                f"wait={result.waiting_time_seconds / 60:.1f} min"
            )


if __name__ == "__main__":
    main()
