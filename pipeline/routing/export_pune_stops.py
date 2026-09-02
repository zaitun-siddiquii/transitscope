from pathlib import Path

import pandas as pd
import requests


URL = "http://localhost:8080/otp/gtfs/v1"

OUTPUT = Path(
    "data/processed/routing/pune_stops_4123.csv"
)


def main():
    query = """
    query {
      stopsByBbox(
        minLat: 18.340249853568075
        minLon: 73.68457070096491
        maxLat: 18.66703248421991
        maxLon: 74.06575344596902
      ) {
        gtfsId
        name
        lat
        lon
        locationType
      }
    }
    """

    response = requests.post(
        URL,
        json={"query": query},
        headers={
            "Content-Type": "application/json"
        },
        timeout=60,
    )

    response.raise_for_status()

    payload = response.json()

    if "errors" in payload:
        raise RuntimeError(
            f"OTP GraphQL error: {payload['errors']}"
        )

    data = payload.get("data")

    if not data or "stopsByBbox" not in data:
        raise RuntimeError(
            f"Unexpected OTP response: {payload}"
        )

    stops = data["stopsByBbox"]

    df = pd.DataFrame(stops)

    if df.empty:
        raise RuntimeError(
            "OTP returned zero stops inside the Pune bbox."
        )

    expected_columns = [
        "gtfsId",
        "name",
        "lat",
        "lon",
        "locationType",
    ]

    missing = [
        col
        for col in expected_columns
        if col not in df.columns
    ]

    if missing:
        raise RuntimeError(
            f"Missing expected columns: {missing}"
        )

    df = df[expected_columns].copy()

    df["gtfsId"] = df["gtfsId"].astype(str)
    df["lat"] = pd.to_numeric(
        df["lat"],
        errors="coerce",
    )
    df["lon"] = pd.to_numeric(
        df["lon"],
        errors="coerce",
    )

    if df["lat"].isna().any() or df["lon"].isna().any():
        raise RuntimeError(
            "Some stops have invalid coordinates."
        )

    if df["gtfsId"].duplicated().any():
        raise RuntimeError(
            "Duplicate GTFS stop IDs returned."
        )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT,
        index=False,
        encoding="utf-8",
    )

    print("=== PUNE STOP EXPORT ===")
    print(f"Stops saved: {len(df)}")
    print(f"Unique GTFS IDs: {df['gtfsId'].nunique()}")
    print(
        f"Latitude range: "
        f"{df['lat'].min()} ? {df['lat'].max()}"
    )
    print(
        f"Longitude range: "
        f"{df['lon'].min()} ? {df['lon'].max()}"
    )
    print(f"File: {OUTPUT}")


if __name__ == "__main__":
    main()
