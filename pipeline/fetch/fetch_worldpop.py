import json
import time
from pathlib import Path

import geopandas as gpd
import requests


WARD_FILE = Path("data/raw/wards/pune_pmc_wards_2026-05-26.geojson")
OUTPUT_FILE = Path("data/processed/population/worldpop_2025_ward_results.json")

API_BASE = "https://api.worldpop.org/v2"
YEAR = 2025
RESOLUTION = "100m"
POLL_SECONDS = 2
TIMEOUT = 60


def submit_population(geometry):
    response = requests.post(
        f"{API_BASE}/population",
        json={
            "geojson": geometry,
            "year": YEAR,
            "resolution": RESOLUTION,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    payload = response.json()

    if "task_id" not in payload:
        raise RuntimeError(f"Unexpected WorldPop response: {payload}")

    return payload["task_id"]


def get_result(task_id):
    while True:
        response = requests.get(
            f"{API_BASE}/tasks/{task_id}",
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()

        status = payload.get("status")

        if status == "success":
            return payload

        if status in {"failure", "failed", "error"}:
            raise RuntimeError(
                f"WorldPop task {task_id} failed: {payload}"
            )

        time.sleep(POLL_SECONDS)


def main():
    if not WARD_FILE.exists():
        raise FileNotFoundError(WARD_FILE)

    gdf = gpd.read_file(WARD_FILE).to_crs("EPSG:4326")

    if len(gdf) != 58:
        raise ValueError(f"Expected 58 wards, found {len(gdf)}")

    results = []

    for i, row in gdf.iterrows():
        ward_id = str(row["wardnum"])

        geometry = row.geometry.__geo_interface__

        print(
            f"[{i + 1}/58] Requesting WorldPop population for ward {ward_id}..."
        )

        task_id = submit_population(geometry)
        result = get_result(task_id)

        population = result.get("result", {}).get("total_population")

        if population is None:
            raise RuntimeError(
                f"No total_population returned for ward {ward_id}: {result}"
            )

        results.append(
            {
                "ward_id": ward_id,
                "population_2025_worldpop": float(population),
                "worldpop_year": YEAR,
                "resolution": RESOLUTION,
                "task_id": task_id,
            }
        )

        print(
            f"    population = {float(population):,.2f}"
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print()
    print(f"Saved {len(results)} ward results to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
