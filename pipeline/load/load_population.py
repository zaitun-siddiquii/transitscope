from pathlib import Path
import os

import geopandas as gpd
import pandas as pd
import psycopg2
from dotenv import load_dotenv


WARD_FILE = Path(
    "data/processed/population/pune_pmc_wards_gis_order.geojson"
)
POP_FILE = Path(
    "data/processed/population/worldpop_2025_pmc_wards.gpkg"
)


def main():
    load_dotenv()

    if not WARD_FILE.exists():
        raise FileNotFoundError(WARD_FILE)

    if not POP_FILE.exists():
        raise FileNotFoundError(POP_FILE)

    wards = gpd.read_file(WARD_FILE)
    population = gpd.read_file(POP_FILE)

    wards = wards[["wardnum", "geometry"]].copy()
    population = population[["wardnum", "sum"]].copy()

    wards["ward_id"] = wards["wardnum"].astype(str)
    population["ward_id"] = population["wardnum"].astype(str)

    merged = wards.merge(
        population[["ward_id", "sum"]],
        on="ward_id",
        how="inner",
        validate="one_to_one",
    )

    if len(merged) != 58:
        raise ValueError(
            f"Expected 58 matched wards, found {len(merged)}"
        )

    if merged["sum"].isna().any():
        raise ValueError("Population contains NULL values")

    if (merged["sum"] < 0).any():
        raise ValueError("Population contains negative values")

    database_url = os.environ["DATABASE_URL"]
    conn = psycopg2.connect(database_url)

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "TRUNCATE TABLE population_zones RESTART IDENTITY CASCADE;"
                )

                for _, row in merged.iterrows():
                    cur.execute(
                        """
                        INSERT INTO population_zones
                            (
                                ward_id,
                                population_estimate,
                                source,
                                vintage_year,
                                confidence,
                                geom
                            )
                        VALUES
                            (
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                ST_Multi(
                                    ST_SetSRID(
                                        ST_GeomFromText(%s),
                                        4326
                                    )
                                )
                            );
                        """,
                        (
                            row["ward_id"],
                            float(row["sum"]),
                            "worldpop_2025_R2025A",
                            2025,
                            "estimated",
                            row.geometry.wkt,
                        ),
                    )

        print("Loaded 58 WorldPop ward populations into PostGIS.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
