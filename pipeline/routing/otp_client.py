from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


OTP_URL = "http://localhost:8080/otp/gtfs/v1"


@dataclass
class Itinerary:
    start: str
    end: str
    duration_seconds: int
    transfers: int
    walk_distance_m: float
    walk_time_seconds: int
    waiting_time_seconds: int


class OTPClient:
    def __init__(
        self,
        url: str = OTP_URL,
        timeout_seconds: int = 190,
    ) -> None:
        self.url = url
        self.timeout_seconds = timeout_seconds

    def _graphql(self, query: str) -> dict[str, Any]:
        response = requests.post(
            self.url,
            json={"query": query},
            headers={
                "Content-Type": "application/json",
                "OTPTimeout": str(self.timeout_seconds * 1000),
            },
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()

        payload = response.json()

        if "errors" in payload:
            raise RuntimeError(
                f"OTP GraphQL error: {payload['errors']}"
            )

        return payload["data"]

    @staticmethod
    def _duration(value: int | float | None) -> int:
        return int(value or 0)

    def plan(
        self,
        origin_lat: float,
        origin_lon: float,
        destination_lat: float,
        destination_lon: float,
        departure_time: str,
        itineraries: int = 3,
    ) -> list[Itinerary]:

        query = f"""
        query {{
          planConnection(
            first: {itineraries}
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
              earliestDeparture: "{departure_time}"
            }}
            modes: {{
              transit: {{
                access: [WALK]
                egress: [WALK]
                transfer: [WALK]
                transit: [
                  {{ mode: BUS }}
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
            searchDateTime
          }}
        }}
        """

        data = self._graphql(query)
        result = data["planConnection"]

        routing_errors = result.get("routingErrors", [])

        if routing_errors:
            raise RuntimeError(
                f"OTP routing errors: {routing_errors}"
            )

        output: list[Itinerary] = []

        for edge in result.get("edges", []):
            node = edge["node"]

            output.append(
                Itinerary(
                    start=node["start"],
                    end=node["end"],
                    duration_seconds=self._duration(
                        node.get("duration")
                    ),
                    transfers=int(
                        node.get("numberOfTransfers") or 0
                    ),
                    walk_distance_m=float(
                        node.get("walkDistance") or 0
                    ),
                    walk_time_seconds=self._duration(
                        node.get("walkTime")
                    ),
                    waiting_time_seconds=self._duration(
                        node.get("waitingTime")
                    ),
                )
            )

        return output


if __name__ == "__main__":
    client = OTPClient()

    results = client.plan(
        origin_lat=18.5204,
        origin_lon=73.8567,
        destination_lat=18.5074,
        destination_lon=73.8077,
        departure_time="2026-08-28T08:00:00+05:30",
        itineraries=3,
    )

    print(f"Itineraries returned: {len(results)}")

    for i, itinerary in enumerate(results, 1):
        print(
            f"{i}. "
            f"{itinerary.start} -> {itinerary.end} | "
            f"{itinerary.duration_seconds}s | "
            f"transfers={itinerary.transfers} | "
            f"walk={itinerary.walk_distance_m:.1f}m | "
            f"wait={itinerary.waiting_time_seconds}s"
        )
