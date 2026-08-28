from pathlib import Path
from zipfile import ZipFile
import io
import os

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv


GTFS_PATH = Path("data/archive/pmpml_gtfs_2026-08-28.zip")


def read_gtfs_csv(zf: ZipFile, filename: str) -> pd.DataFrame | None:
    if filename not in zf.namelist():
        return None

    with zf.open(filename) as f:
        return pd.read_csv(
            io.BytesIO(f.read()),
            dtype=str,
            keep_default_na=False,
        )


def rows(df: pd.DataFrame, columns: list[str]):
    out = df.reindex(columns=columns).copy()
    out = out.replace("", None)
    return list(out.itertuples(index=False, name=None))


def get_connection():
    load_dotenv()
    database_url = os.environ["DATABASE_URL"]
    return psycopg2.connect(database_url)


def truncate_tables(conn):
    tables = [
        "stop_times",
        "shapes",
        "trips",
        "routes",
        "stops",
        "calendar_dates",
        "calendar",
        "feed_info",
        "agency",
    ]

    with conn.cursor() as cur:
        cur.execute(
            "TRUNCATE TABLE "
            + ", ".join(tables)
            + " RESTART IDENTITY CASCADE;"
        )


def insert_many(conn, table: str, columns: list[str], data: list[tuple]):
    if not data:
        return

    sql = f"""
        INSERT INTO {table} ({", ".join(columns)})
        VALUES %s
    """

    with conn.cursor() as cur:
        execute_values(cur, sql, data, page_size=5000)


def load_feed():
    if not GTFS_PATH.exists():
        raise FileNotFoundError(f"GTFS file not found: {GTFS_PATH}")

    with ZipFile(GTFS_PATH, "r") as zf:
        required = [
            "agency.txt",
            "routes.txt",
            "stops.txt",
            "trips.txt",
            "stop_times.txt",
            "calendar.txt",
        ]

        missing = [f for f in required if f not in zf.namelist()]
        if missing:
            raise ValueError(f"Missing required GTFS files: {missing}")

        agency = read_gtfs_csv(zf, "agency.txt")
        feed_info = read_gtfs_csv(zf, "feed_info.txt")
        routes = read_gtfs_csv(zf, "routes.txt")
        stops = read_gtfs_csv(zf, "stops.txt")
        trips = read_gtfs_csv(zf, "trips.txt")
        stop_times = read_gtfs_csv(zf, "stop_times.txt")
        calendar = read_gtfs_csv(zf, "calendar.txt")
        calendar_dates = read_gtfs_csv(zf, "calendar_dates.txt")
        shapes = read_gtfs_csv(zf, "shapes.txt")

    # Convert numeric fields.
    routes["route_type"] = pd.to_numeric(routes["route_type"], errors="raise")
    stops["stop_lat"] = pd.to_numeric(stops["stop_lat"], errors="raise")
    stops["stop_lon"] = pd.to_numeric(stops["stop_lon"], errors="raise")

    if "wheelchair_boarding" in stops.columns:
        stops["wheelchair_boarding"] = pd.to_numeric(
            stops["wheelchair_boarding"], errors="coerce"
        ).fillna(0).astype(int)
    else:
        stops["wheelchair_boarding"] = 0

    if "direction_id" in trips.columns:
        trips["direction_id"] = pd.to_numeric(
            trips["direction_id"], errors="coerce"
        )
    else:
        trips["direction_id"] = None

    if "stop_sequence" in stop_times.columns:
        stop_times["stop_sequence"] = pd.to_numeric(
            stop_times["stop_sequence"], errors="raise"
        )

    if shapes is not None:
        shapes["shape_pt_sequence"] = pd.to_numeric(
            shapes["shape_pt_sequence"], errors="raise"
        )
        shapes["shape_pt_lat"] = pd.to_numeric(
            shapes["shape_pt_lat"], errors="raise"
        )
        shapes["shape_pt_lon"] = pd.to_numeric(
            shapes["shape_pt_lon"], errors="raise"
        )

    conn = get_connection()

    try:
        truncate_tables(conn)

        # -------------------------
        # agency
        # -------------------------
        insert_many(
            conn,
            "agency",
            ["agency_id", "agency_name", "agency_url", "agency_timezone"],
            rows(
                agency,
                ["agency_id", "agency_name", "agency_url", "agency_timezone"],
            ),
        )

        # -------------------------
        # feed_info
        # -------------------------
        if feed_info is not None and not feed_info.empty:
            insert_many(
                conn,
                "feed_info",
                [
                    "feed_publisher_name",
                    "feed_publisher_url",
                    "feed_lang",
                    "feed_start_date",
                    "feed_end_date",
                    "feed_version",
                ],
                rows(
                    feed_info,
                    [
                        "feed_publisher_name",
                        "feed_publisher_url",
                        "feed_lang",
                        "feed_start_date",
                        "feed_end_date",
                        "feed_version",
                    ],
                ),
            )

        # -------------------------
        # routes
        # -------------------------
        insert_many(
            conn,
            "routes",
            [
                "route_id",
                "agency_id",
                "route_short_name",
                "route_long_name",
                "route_type",
                "route_color",
            ],
            rows(
                routes,
                [
                    "route_id",
                    "agency_id",
                    "route_short_name",
                    "route_long_name",
                    "route_type",
                    "route_color",
                ],
            ),
        )

        # -------------------------
        # stops
        # -------------------------
        stop_data = []
        for r in rows(
            stops,
            [
                "stop_id",
                "stop_name",
                "stop_lat",
                "stop_lon",
                "wheelchair_boarding",
            ],
        ):
            stop_data.append(
                (
                    r[0],
                    r[1],
                    float(r[2]),
                    float(r[3]),
                    int(r[4] or 0),
                )
            )

        with conn.cursor() as cur:
            execute_values(
                cur,
                """
                INSERT INTO stops
                    (stop_id, stop_name, stop_lat, stop_lon,
                     wheelchair_boarding, geom)
                VALUES %s
                """,
                [
                    (
                        stop_id,
                        stop_name,
                        lat,
                        lon,
                        wheelchair,
                        f"POINT({lon} {lat})",
                    )
                    for stop_id, stop_name, lat, lon, wheelchair in stop_data
                ],
                template="""(
                    %s, %s, %s, %s, %s,
                    ST_SetSRID(ST_GeomFromText(%s), 4326)
                )""",
                page_size=5000,
            )

        # -------------------------
        # trips
        # -------------------------
        trips_rows = rows(
            trips,
            [
                "trip_id",
                "route_id",
                "service_id",
                "trip_headsign",
                "direction_id",
                "shape_id",
            ],
        )

        trips_rows = [
            (
                r[0],
                r[1],
                r[2],
                r[3],
                int(r[4]) if r[4] not in (None, "") else None,
                r[5],
            )
            for r in trips_rows
        ]

        insert_many(
            conn,
            [
                "trip_id",
                "route_id",
                "service_id",
                "trip_headsign",
                "direction_id",
                "shape_id",
            ].__str__() if False else "trips",
            [
                "trip_id",
                "route_id",
                "service_id",
                "trip_headsign",
                "direction_id",
                "shape_id",
            ],
            trips_rows,
        )

        # -------------------------
        # stop_times
        # -------------------------
        insert_many(
            conn,
            "stop_times",
            [
                "trip_id",
                "stop_id",
                "stop_sequence",
                "arrival_time",
                "departure_time",
            ],
            [
                (
                    r[0],
                    r[1],
                    int(r[2]),
                    r[3],
                    r[4],
                )
                for r in rows(
                    stop_times,
                    [
                        "trip_id",
                        "stop_id",
                        "stop_sequence",
                        "arrival_time",
                        "departure_time",
                    ],
                )
            ],
        )

        # -------------------------
        # calendar
        # -------------------------
        calendar_rows = rows(
            calendar,
            [
                "service_id",
                "monday",
                "tuesday",
                "wednesday",
                "thursday",
                "friday",
                "saturday",
                "sunday",
                "start_date",
                "end_date",
            ],
        )

        calendar_rows = [
            (
                r[0],
                *[
                    int(x) if x not in (None, "") else None
                    for x in r[1:8]
                ],
                r[8],
                r[9],
            )
            for r in calendar_rows
        ]

        insert_many(
            conn,
            "calendar",
            [
                "service_id",
                "monday",
                "tuesday",
                "wednesday",
                "thursday",
                "friday",
                "saturday",
                "sunday",
                "start_date",
                "end_date",
            ],
            calendar_rows,
        )

        # -------------------------
        # calendar_dates
        # -------------------------
        if calendar_dates is not None and not calendar_dates.empty:
            cd_rows = rows(
                calendar_dates,
                ["service_id", "date", "exception_type"],
            )

            insert_many(
                conn,
                "calendar_dates",
                ["service_id", "service_date", "exception_type"],
                [
                    (
                        r[0],
                        r[1],
                        int(r[2]),
                    )
                    for r in cd_rows
                ],
            )

        # -------------------------
        # shapes
        # -------------------------
        if shapes is not None and not shapes.empty:
            shape_rows = [
                (
                    r[0],
                    int(r[1]),
                    f"POINT({float(r[3])} {float(r[2])})",
                )
                for r in rows(
                    shapes,
                    [
                        "shape_id",
                        "shape_pt_sequence",
                        "shape_pt_lat",
                        "shape_pt_lon",
                    ],
                )
            ]

            with conn.cursor() as cur:
                execute_values(
                    cur,
                    """
                    INSERT INTO shapes
                        (shape_id, shape_pt_sequence, geom)
                    VALUES %s
                    """,
                    shape_rows,
                    template="""(
                        %s, %s,
                        ST_SetSRID(ST_GeomFromText(%s), 4326)
                    )""",
                    page_size=5000,
                )

        conn.commit()

        print(
            f"Loaded feed successfully:"
            f" {len(routes):,} routes,"
            f" {len(stops):,} stops,"
            f" {len(trips):,} trips,"
            f" {len(stop_times):,} stop_times"
        )

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    load_feed()
