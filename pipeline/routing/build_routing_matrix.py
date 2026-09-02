from __future__ import annotations

import csv
import json
from shapely.geometry import shape
import sys
import time
from pathlib import Path
from typing import Any
import threading
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import pandas as pd
import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ============================================================
# CONFIGURATION
# ============================================================

TEST_MODE = False

OTP_URL = "http://localhost:8080/otp/gtfs/v1"

ORIGINS_FILE = Path(
    "data/processed/population/ward_origins.geojson"
)

DESTINATIONS_FILE = Path(
    "data/processed/destinations/final_destinations.csv"
)

TEST_OUTPUT_FILE = Path(
    "data/processed/routing/accessibility_matrix_test.csv"
)

FULL_OUTPUT_FILE = Path(
    "data/processed/routing/accessibility_matrix_full.csv"
)

OUTPUT_FILE = TEST_OUTPUT_FILE if TEST_MODE else FULL_OUTPUT_FILE

DEPARTURE_TIME = "2026-08-28T08:00:00+05:30"

SEARCH_WINDOW = "PT90M"

REQUEST_TIMEOUT = 190
MAX_RETRIES = 3
REQUEST_DELAY = 0.05

TRANSIT_ONLY = True
FIRST = 1
TEST_WARDS = 5
TEST_DESTINATIONS = 10
MAX_WORKERS = 4
MAX_PAIRS: int | None = 14000

FIELDNAMES = [
    "ward_id",
    "destination_id",
    "destination_name",
    "category",
    "subcategory",
    "departure_time",
    "status",
    "error",
    "start",
    "end",
    "duration_seconds",
    "transfers",
    "walk_distance_m",
    "walk_time_seconds",
    "waiting_time_seconds",
]


# ============================================================
# GRAPHQL REQUEST
# ============================================================

def graphql(query: str) -> dict[str, Any]:
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.post(
                OTP_URL,
                json={"query": query},
                headers={
                    "Content-Type": "application/json",
                    "OTPTimeout": str(
                        REQUEST_TIMEOUT * 1000
                    ),
                },
                timeout=REQUEST_TIMEOUT,
            )

            response.raise_for_status()

            payload = response.json()

            if "errors" in payload:
                raise RuntimeError(
                    f"OTP GraphQL error: {payload['errors']}"
                )

            return payload["data"]

        except (
            requests.RequestException,
            RuntimeError,
            ValueError,
        ) as exc:

            last_error = exc

            print(
                f"    attempt {attempt}/{MAX_RETRIES} failed: "
                f"{exc}"
            )

            if attempt < MAX_RETRIES:
                time.sleep(attempt * 1.5)

    raise RuntimeError(
        f"OTP request failed after {MAX_RETRIES} attempts: "
        f"{last_error}"
    )


# ============================================================
# ROUTE ONE OD PAIR
# ============================================================

def route(
    origin_lat: float,
    origin_lon: float,
    destination_lat: float,
    destination_lon: float,
) -> dict[str, Any]:

    query = f"""
    query {{
      planConnection(
        first: {FIRST}

        origin: {{
          location: {{
            coordinate: {{
              latitude: {origin_lat}
              longitude: {origin_lon}
            }}
          }}
        }}

        destination: {{
          location: {{
            coordinate: {{
              latitude: {destination_lat}
              longitude: {destination_lon}
            }}
          }}
        }}

        dateTime: {{
          earliestDeparture: "{DEPARTURE_TIME}"
        }}

        searchWindow: "{SEARCH_WINDOW}"

        modes: {{
          transitOnly: {str(TRANSIT_ONLY).lower()}

          transit: {{
            access: [WALK]
            egress: [WALK]
            transfer: [WALK]
            transit: [
              {{
                mode: BUS
              }}
            ]
          }}
        }}
      ) {{

        edges {{
          node {{
            start
            end
            duration
            numberOfTransfers
            walkDistance
            walkTime
            waitingTime
          }}
        }}

        routingErrors {{
          code
          description
          inputField
        }}
      }}
    }}
    """

    data = graphql(query)

    result = data["planConnection"]

    routing_errors = result.get("routingErrors") or []
    edges = result.get("edges") or []

    if routing_errors:

        only_walking_better = all(
            error.get("code") == "WALKING_BETTER_THAN_TRANSIT"
            for error in routing_errors
        )

        if only_walking_better and not edges:
            return {
                "status": "NO_TRANSIT_ITINERARY",
                "error": "WALKING_BETTER_THAN_TRANSIT",
            }

        return {
            "status": "ROUTING_ERROR",
            "error": str(routing_errors),
        }

    if not edges:
        return {
            "status": "NO_TRANSIT_ITINERARY",
            "error": "",
        }

    itinerary = edges[0]["node"]

    return {
        "status": "OK",
        "error": "",
        "start": itinerary.get("start"),
        "end": itinerary.get("end"),
        "duration_seconds": itinerary.get("duration"),
        "transfers": itinerary.get("numberOfTransfers"),
        "walk_distance_m": itinerary.get("walkDistance"),
        "walk_time_seconds": itinerary.get("walkTime"),
        "waiting_time_seconds": itinerary.get("waitingTime"),
    }


def load_inputs():

    # --------------------------------------------------------
    # Load ward origins directly from GeoJSON.
    # Avoid gpd.read_file() because Pyogrio's native DLL
    # is blocked in the current Windows environment.
    # --------------------------------------------------------

    with open(ORIGINS_FILE, "r", encoding="utf-8") as f:
        geojson = json.load(f)

    origins = gpd.GeoDataFrame(
        [
            {
                **feature["properties"],
                "geometry": shape(feature["geometry"]),
            }
            for feature in geojson["features"]
        ],
        crs="EPSG:4326",
    )

    # --------------------------------------------------------
    # Load actual destination universe
    # --------------------------------------------------------

    destinations = pd.read_csv(
        DESTINATIONS_FILE
    )

    # --------------------------------------------------------
    # Validate origins
    # --------------------------------------------------------

    if len(origins) != 58:
        raise ValueError(
            f"Expected 58 origins, found {len(origins)}"
        )

    # --------------------------------------------------------
    # Validate destinations
    # --------------------------------------------------------

    if destinations.empty:
        raise ValueError(
            "Destination dataset is empty."
        )

    required_columns = [
        "destination_id",
        "name",
        "category",
        "subcategory",
        "latitude",
        "longitude",
    ]

    missing = [
        column
        for column in required_columns
        if column not in destinations.columns
    ]

    if missing:
        raise ValueError(
            "Destination dataset is missing columns: "
            + str(missing)
        )

    return origins, destinations


# ============================================================
# RESUME SUPPORT
# ============================================================

def load_completed(target_file: Path | None = None) -> set[tuple[str, str]]:

    file_path = target_file or (TEST_OUTPUT_FILE if TEST_MODE else FULL_OUTPUT_FILE)
    completed = set()

    if not file_path.exists():
        return completed

    with file_path.open(
        "r",
        newline="",
        encoding="utf-8",
    ) as f:

        reader = csv.DictReader(f)

        for row in reader:

            ward_id = row.get("ward_id")
            destination_id = row.get(
                "destination_id"
            )

            if ward_id and destination_id:
                completed.add(
                    (ward_id, destination_id)
                )

    return completed


# ============================================================
# PREFLIGHT INSPECTION
# ============================================================

def preflight(test_mode: bool | None = None, max_pairs: int | None = None) -> dict[str, Any]:

    is_test = TEST_MODE if test_mode is None else test_mode
    limit = MAX_PAIRS if max_pairs is None else max_pairs
    origins, destinations = load_inputs()

    origins = (
        origins
        .sort_values("ward_id")
        .reset_index(drop=True)
    )

    destinations = (
        destinations
        .sort_values("destination_id")
        .reset_index(drop=True)
    )

    if is_test:
        origins = origins.head(TEST_WARDS).copy()
        destinations = destinations.head(TEST_DESTINATIONS).copy()

    total_pairs = len(origins) * len(destinations)
    target_output = TEST_OUTPUT_FILE if is_test else FULL_OUTPUT_FILE
    completed = load_completed(target_output)
    remaining = total_pairs - len(completed)
    pairs_this_run = min(remaining, limit) if limit is not None else remaining

    info = {
        "mode": "TEST (5x10)" if is_test else "PRODUCTION (FULL)",
        "wards": len(origins),
        "destinations": len(destinations),
        "total_pairs": total_pairs,
        "completed": len(completed),
        "remaining": remaining,
        "run_limit": limit if limit is not None else "None (unlimited)",
        "pairs_this_run": pairs_this_run,
        "max_workers": MAX_WORKERS,
        "departure_time": DEPARTURE_TIME,
        "search_window": SEARCH_WINDOW,
        "transit_only": TRANSIT_ONLY,
        "output_file": target_output,
    }

    print()
    print("=== TRANSITSCOPE PREFLIGHT INSPECTION ===")
    print(f"Mode:                      {info['mode']}")
    print(f"Wards:                     {info['wards']}")
    print(f"Destinations:              {info['destinations']}")
    print(f"Total OD pairs:            {info['total_pairs']}")
    print(f"Already completed:         {info['completed']}")
    print(f"Remaining:                 {info['remaining']}")
    print(f"Current run limit:         {info['run_limit']}")
    print(f"Pairs to process this run: {info['pairs_this_run']}")
    print(f"MAX_WORKERS:               {info['max_workers']}")
    print(f"Departure time:            {info['departure_time']}")
    print(f"Search window:             {info['search_window']}")
    print(f"Transit only:              {info['transit_only']}")
    print(f"Output file:               {info['output_file']}")
    print()

    return info


# ============================================================
# MAIN
# ============================================================

def main():

    print("Loading inputs...")

    origins, destinations = load_inputs()

    origins = (
        origins
        .sort_values("ward_id")
        .reset_index(drop=True)
    )

    destinations = (
        destinations
        .sort_values("destination_id")
        .reset_index(drop=True)
    )

    if TEST_MODE:
        origins = origins.head(TEST_WARDS).copy()
        destinations = destinations.head(TEST_DESTINATIONS).copy()

    total_pairs = (
        len(origins) * len(destinations)
    )

    target_output = TEST_OUTPUT_FILE if TEST_MODE else FULL_OUTPUT_FILE

    target_output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    completed = load_completed(target_output)

    if not target_output.exists():

        with target_output.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as f:

            writer = csv.DictWriter(
                f,
                fieldnames=FIELDNAMES,
            )

            writer.writeheader()

    remaining = total_pairs - len(completed)
    run_limit_str = str(MAX_PAIRS) if MAX_PAIRS is not None else "None (unlimited)"
    pairs_this_run = min(remaining, MAX_PAIRS) if MAX_PAIRS is not None else remaining

    print()
    print("=== TRANSITSCOPE ACCESSIBILITY MATRIX ===")
    print(f"Mode:                      {'TEST (5x10)' if TEST_MODE else 'PRODUCTION (FULL)'}")
    print(f"Wards:                     {len(origins)}")
    print(f"Destinations:              {len(destinations)}")
    print(f"Total OD pairs:            {total_pairs}")
    print(f"Already completed:         {len(completed)}")
    print(f"Remaining:                 {remaining}")
    print(f"Current run limit:         {run_limit_str}")
    print(f"Pairs to process this run: {pairs_this_run}")
    print(f"Departure:                 {DEPARTURE_TIME}")
    print(f"Search window:             {SEARCH_WINDOW}")
    print(f"Transit only:              {TRANSIT_ONLY}")
    print(f"Concurrency workers:       {MAX_WORKERS}")
    print(f"Output file:               {target_output}")
    print()

    if remaining == 0 or pairs_this_run == 0:
        print("Nothing to do.")
        return

    # Find the pairs that need processing up to MAX_PAIRS
    pairs_to_process = []
    for _, origin in origins.iterrows():
        ward_id = str(origin["ward_id"])
        for _, destination in destinations.iterrows():
            destination_id = str(destination["destination_id"])
            pair = (ward_id, destination_id)
            if pair not in completed:
                pairs_to_process.append((origin, destination))
                if MAX_PAIRS is not None and len(pairs_to_process) >= MAX_PAIRS:
                    break
        if MAX_PAIRS is not None and len(pairs_to_process) >= MAX_PAIRS:
            break

    total_to_process = len(pairs_to_process)

    # Counters and locks for concurrent run
    stats = {
        "successful": 0,
        "no_itinerary": 0,
        "routing_errors": 0,
        "request_errors": 0,
        "processed": 0,
    }
    csv_lock = threading.Lock()

    with target_output.open(
        "a",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=FIELDNAMES,
        )

        def process_pair(origin, destination):
            ward_id = str(origin["ward_id"])
            origin_lat = float(origin.geometry.y)
            origin_lon = float(origin.geometry.x)
            destination_id = str(destination["destination_id"])
            dest_lat = float(destination["latitude"])
            dest_lon = float(destination["longitude"])
            dest_name = destination["name"]

            try:
                result = route(
                    origin_lat=origin_lat,
                    origin_lon=origin_lon,
                    destination_lat=dest_lat,
                    destination_lon=dest_lon,
                )
            except Exception as exc:
                result = {
                    "status": "REQUEST_ERROR",
                    "error": repr(exc),
                }

            status = result["status"]

            with csv_lock:
                stats["processed"] += 1
                if status == "OK":
                    stats["successful"] += 1
                elif status == "NO_TRANSIT_ITINERARY":
                    stats["no_itinerary"] += 1
                elif status == "ROUTING_ERROR":
                    stats["routing_errors"] += 1
                else:
                    stats["request_errors"] += 1

                try:
                    print(
                        f"[{stats['processed']}/{total_to_process}] "
                        f"Ward {ward_id} ? "
                        f"{destination_id} | "
                        f"{dest_name}"
                    )
                except Exception:
                    clean_name = str(dest_name).encode("ascii", "replace").decode("ascii")
                    print(
                        f"[{stats['processed']}/{total_to_process}] "
                        f"Ward {ward_id} ? "
                        f"{destination_id} | "
                        f"{clean_name}"
                    )

                writer.writerow(
                    {
                        "ward_id": ward_id,
                        "destination_id": destination_id,
                        "destination_name": dest_name,
                        "category": destination["category"],
                        "subcategory": destination["subcategory"],
                        "departure_time": DEPARTURE_TIME,
                        "status": status,
                        "error": result.get("error", ""),
                        "start": result.get("start"),
                        "end": result.get("end"),
                        "duration_seconds": result.get(
                            "duration_seconds"
                        ),
                        "transfers": result.get(
                            "transfers"
                        ),
                        "walk_distance_m": result.get(
                            "walk_distance_m"
                        ),
                        "walk_time_seconds": result.get(
                            "walk_time_seconds"
                        ),
                        "waiting_time_seconds": result.get(
                            "waiting_time_seconds"
                        ),
                    }
                )
                f.flush()
                completed.add((ward_id, destination_id))

            if REQUEST_DELAY > 0:
                time.sleep(REQUEST_DELAY)

        if MAX_WORKERS > 1:
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = [executor.submit(process_pair, o, d) for o, d in pairs_to_process]
                for future in futures:
                    future.result()
        else:
            for origin, destination in pairs_to_process:
                process_pair(origin, destination)

    print()
    print("=== MATRIX RUN COMPLETE ===")
    print(f"Processed:             {stats['processed']}")
    print(f"OK:                    {stats['successful']}")
    print(f"No transit itinerary:  {stats['no_itinerary']}")
    print(f"Routing errors:        {stats['routing_errors']}")
    print(f"Request errors:        {stats['request_errors']}")
    print(f"Output:                {target_output}")


if __name__ == "__main__":
    main()
