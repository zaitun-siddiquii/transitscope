from __future__ import annotations

import csv
import time
from pathlib import Path
from typing import Any

import geopandas as gpd
import requests


OTP_URL = "http://localhost:8080/otp/gtfs/v1"

ORIGINS_FILE = Path(
    "data/processed/population/ward_origins.geojson"
)

STOPS_FILE = Path(
    "data/processed/routing/analysis_stops.csv"
)

OUTPUT_FILE = Path(
    "data/processed/routing/ward_stop_accessibility.csv"
)

DEPARTURE_TIME = "2026-08-28T08:00:00+05:30"

SEARCH_WINDOW = "PT90M"

REQUEST_TIMEOUT = 190
MAX_RETRIES = 3
REQUEST_DELAY = 0.05

FIRST = 1

FIELDNAMES = [
    "ward_id",
    "analysis_stop_id",
    "gtfs_stop_id",
    "stop_name",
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
                    payload["errors"]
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
        f"OTP request failed: {last_error}"
    )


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
          transitOnly: true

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

    routing_errors = result.get(
        "routingErrors"
    ) or []

    edges = result.get("edges") or []

    if routing_errors:

        only_walking_better = all(
            error.get("code")
            == "WALKING_BETTER_THAN_TRANSIT"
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
        "duration_seconds": itinerary.get(
            "duration"
        ),
        "transfers": itinerary.get(
            "numberOfTransfers"
        ),
        "walk_distance_m": itinerary.get(
            "walkDistance"
        ),
        "walk_time_seconds": itinerary.get(
            "walkTime"
        ),
        "waiting_time_seconds": itinerary.get(
            "waitingTime"
        ),
    }


def load_completed() -> set[tuple[str, str]]:

    completed = set()

    if not OUTPUT_FILE.exists():
        return completed

    with OUTPUT_FILE.open(
        "r",
        newline="",
        encoding="utf-8",
    ) as f:

        reader = csv.DictReader(f)

        for row in reader:

            ward_id = row.get("ward_id")
            stop_id = row.get("analysis_stop_id")

            if ward_id and stop_id:
                completed.add(
                    (ward_id, stop_id)
                )

    return completed


def main():

    print("Loading ward origins...")
    origins = gpd.read_file(
        ORIGINS_FILE
    )

    print("Loading analysis stops...")
    stops = gpd.read_file(
        STOPS_FILE
    )

    if len(origins) != 58:
        raise ValueError(
            f"Expected 58 wards, found {len(origins)}"
        )

    if len(stops) != 200:
        raise ValueError(
            f"Expected 200 analysis stops, found {len(stops)}"
        )

    origins = (
        origins
        .sort_values("ward_id")
        .reset_index(drop=True)
    )

    stops = (
        stops
        .sort_values("analysis_stop_id")
        .reset_index(drop=True)
    )

    total_pairs = (
        len(origins) * len(stops)
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not OUTPUT_FILE.exists():

        with OUTPUT_FILE.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as f:

            writer = csv.DictWriter(
                f,
                fieldnames=FIELDNAMES,
            )

            writer.writeheader()

    completed = load_completed()

    remaining = (
        total_pairs - len(completed)
    )

    print()
    print(
        "=== WARD ? ANALYSIS STOP MATRIX ==="
    )
    print(
        f"Wards:              {len(origins)}"
    )
    print(
        f"Analysis stops:      {len(stops)}"
    )
    print(
        f"Total OD pairs:      {total_pairs}"
    )
    print(
        f"Already completed:   {len(completed)}"
    )
    print(
        f"Remaining:           {remaining}"
    )
    print(
        f"Departure:           {DEPARTURE_TIME}"
    )
    print(
        f"Search window:       {SEARCH_WINDOW}"
    )
    print()

    if remaining == 0:
        print("All pairs already complete.")
        return

    processed = 0
    successful = 0
    no_itinerary = 0
    routing_errors = 0
    request_errors = 0

    with OUTPUT_FILE.open(
        "a",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=FIELDNAMES,
        )

        for _, origin in origins.iterrows():

            ward_id = str(
                origin["ward_id"]
            )

            origin_lat = float(
                origin.geometry.y
            )

            origin_lon = float(
                origin.geometry.x
            )

            for _, stop in stops.iterrows():

                analysis_stop_id = str(
                    stop["analysis_stop_id"]
                )

                pair = (
                    ward_id,
                    analysis_stop_id,
                )

                if pair in completed:
                    continue

                processed += 1

                print(
                    f"[{processed}/{remaining}] "
                    f"Ward {ward_id} ? "
                    f"{analysis_stop_id} | "
                    f"{stop['name']}"
                )

                try:

                    result = route(
                        origin_lat=origin_lat,
                        origin_lon=origin_lon,
                        destination_lat=float(
                            stop["lat"]
                        ),
                        destination_lon=float(
                            stop["lon"]
                        ),
                    )

                except Exception as exc:

                    result = {
                        "status": "REQUEST_ERROR",
                        "error": repr(exc),
                    }

                status = result["status"]

                if status == "OK":
                    successful += 1
                elif status == "NO_TRANSIT_ITINERARY":
                    no_itinerary += 1
                elif status == "ROUTING_ERROR":
                    routing_errors += 1
                else:
                    request_errors += 1

                writer.writerow(
                    {
                        "ward_id": ward_id,
                        "analysis_stop_id": analysis_stop_id,
                        "gtfs_stop_id": stop["gtfsId"],
                        "stop_name": stop["name"],
                        "departure_time": DEPARTURE_TIME,
                        "status": status,
                        "error": result.get(
                            "error",
                            "",
                        ),
                        "start": result.get(
                            "start"
                        ),
                        "end": result.get(
                            "end"
                        ),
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
                completed.add(pair)

                time.sleep(
                    REQUEST_DELAY
                )

    print()
    print("=== MATRIX RUN COMPLETE ===")
    print(
        f"Processed:             {processed}"
    )
    print(
        f"OK:                    {successful}"
    )
    print(
        f"No transit itinerary:  {no_itinerary}"
    )
    print(
        f"Routing errors:        {routing_errors}"
    )
    print(
        f"Request errors:        {request_errors}"
    )
    print(
        f"Output:                {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()
