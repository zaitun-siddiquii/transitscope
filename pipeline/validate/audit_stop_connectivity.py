import random
import csv
import requests
from pathlib import Path

URL = "http://localhost:8080/otp/gtfs/v1"

MIN_LAT = 18.340249853568075
MIN_LON = 73.68457070096491
MAX_LAT = 18.66703248421991
MAX_LON = 74.06575344596902

SAMPLE_SIZE = 500
SEED = 42


def graphql(query):
    response = requests.post(
        URL,
        json={"query": query},
        headers={"OTPTimeout": "180000"},
        timeout=190,
    )
    response.raise_for_status()

    payload = response.json()

    if "errors" in payload:
        raise RuntimeError(payload["errors"])

    return payload["data"]


def main():
    query = f"""
    query {{
      stopsByBbox(
        minLat: {MIN_LAT}
        minLon: {MIN_LON}
        maxLat: {MAX_LAT}
        maxLon: {MAX_LON}
      ) {{
        gtfsId
        name
        lat
        lon
      }}
    }}
    """

    stops = graphql(query)["stopsByBbox"]

    random.seed(SEED)
    sample = random.sample(stops, min(SAMPLE_SIZE, len(stops)))

    results = []

    for i, stop in enumerate(sample, 1):
        print(f"[{i}/{len(sample)}] {stop['gtfsId']} - {stop['name']}")

        query = f"""
        query {{
          nearest(
            lat: {stop['lat']}
            lon: {stop['lon']}
            maxDistance: 100
            maxResults: 5
            filterByPlaceTypes: [STOP]
          ) {{
            edges {{
              node {{
                distance
                place {{
                  ... on Stop {{
                    gtfsId
                    name
                  }}
                }}
              }}
            }}
          }}
        }}
        """

        edges = graphql(query)["nearest"]["edges"]

        matching = [
            e["node"]
            for e in edges
            if e["node"]["place"].get("gtfsId") == stop["gtfsId"]
        ]

        if matching:
            status = "CONNECTED"
            distance = matching[0]["distance"]
        else:
            status = "NOT_CONNECTED"
            distance = None

        results.append({
            "gtfs_id": stop["gtfsId"],
            "name": stop["name"],
            "lat": stop["lat"],
            "lon": stop["lon"],
            "status": status,
            "network_distance_m": distance,
        })

    output = Path(
        "data/processed/osm/stop_connectivity_audit_500.csv"
    )
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    connected = sum(
        r["status"] == "CONNECTED"
        for r in results
    )

    not_connected = len(results) - connected

    print()
    print("=== PUNE BUFFER STOP CONNECTIVITY AUDIT ===")
    print(f"Stops inside 5 km bbox: {len(stops)}")
    print(f"Stops tested: {len(results)}")
    print(f"Connected: {connected}")
    print(f"Not connected: {not_connected}")
    print(f"Connectivity rate: {connected / len(results) * 100:.1f}%")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
